// Generates original synth tracks (WAV) and beatmaps for Pulse Grid.
const fs = require('fs');
const SR = 22050;
const songs = [
  { id: 'neon', title: 'Neon Drift', bpm: 124, root: 55.0, scale: [0, 3, 5, 7, 10], bars: 32, seed: 7 },
  { id: 'bloom', title: 'Static Bloom', bpm: 142, root: 73.42, scale: [0, 2, 3, 7, 8], bars: 36, seed: 21 },
];
function rng(seed) { let s = seed; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
const noteHz = (root, semis) => root * Math.pow(2, semis / 12);

for (const song of songs) {
  const rand = rng(song.seed);
  const beat = 60 / song.bpm;
  const total = song.bars * 4 * beat + 2;
  const buf = new Float32Array(Math.ceil(total * SR));
  const add = (t, dur, fn, gain) => {
    const s0 = Math.floor(t * SR), n = Math.floor(dur * SR);
    for (let i = 0; i < n && s0 + i < buf.length; i++) buf[s0 + i] += fn(i / SR, i / n) * gain;
  };
  const kick = (t) => add(t, 0.28, (x, p) => Math.sin(2 * Math.PI * (45 + 110 * Math.exp(-x * 28)) * x) * Math.exp(-x * 9), 0.9);
  const snare = (t) => add(t, 0.2, (x) => (rand() * 2 - 1) * Math.exp(-x * 22) + Math.sin(2 * Math.PI * 190 * x) * Math.exp(-x * 30) * 0.5, 0.45);
  const hat = (t, g) => add(t, 0.05, (x) => (rand() * 2 - 1) * Math.exp(-x * 90), g);
  const bass = (t, dur, f) => add(t, dur, (x, p) => { const ph = (x * f) % 1; return (ph * 2 - 1) * 0.6 * (1 - p) * Math.min(1, x * 200) * 0.7 + Math.sin(2 * Math.PI * f * x) * 0.4; }, 0.38);
  const lead = (t, dur, f) => add(t, dur, (x, p) => { const e = Math.exp(-x * 7); return (Math.sign(Math.sin(2 * Math.PI * f * x)) * 0.35 + Math.sin(2 * Math.PI * f * 2 * x) * 0.2) * e; }, 0.3);

  const notes = [];
  let deg = 2, cx = 1, cy = 1;
  const prog = [0, 0, 3, 4]; // scale degree roots per bar group
  for (let bar = 0; bar < song.bars; bar++) {
    const bt = 2 + bar * 4 * beat; // 2s lead-in
    const rootDeg = prog[Math.floor(bar / 2) % 4];
    const bf = noteHz(song.root, song.scale[rootDeg % song.scale.length]);
    for (let b = 0; b < 4; b++) {
      const t = bt + b * beat;
      if (bar >= 2) { kick(t); if (b % 2 === 1) snare(t); }
      bass(t, beat * 0.9, bf);
      if (bar >= 2) { hat(t, 0.12); hat(t + beat / 2, 0.2); }
      for (let h = 0; h < 2; h++) {
        const tt = t + h * beat / 2;
        const play = bar >= 4 && (h === 0 || rand() < 0.65);
        if (!play) continue;
        deg = Math.max(0, Math.min(9, deg + Math.floor(rand() * 5) - 2));
        const semis = song.scale[deg % 5] + 12 * Math.floor(deg / 5) + 12;
        lead(tt, beat * 0.45, noteHz(song.root, semis));
        // beatmap: walk the cursor one step at a time so it is always reachable
        const dir = Math.floor(rand() * 4);
        let nx = cx + [1, -1, 0, 0][dir], ny = cy + [0, 0, 1, -1][dir];
        if (nx < 0 || nx > 2 || ny < 0 || ny > 2 || (rand() < 0.15)) { nx = 1 + Math.floor(rand() * 3) - 1; ny = 1 + Math.floor(rand() * 3) - 1; }
        cx = nx; cy = ny;
        notes.push({ t: +tt.toFixed(4), x: cx, y: cy, h, bar });
      }
    }
  }
  // normalise + write wav
  let peak = 0; for (const v of buf) peak = Math.max(peak, Math.abs(v));
  const pcm = Buffer.alloc(buf.length * 2);
  for (let i = 0; i < buf.length; i++) pcm.writeInt16LE(Math.max(-32767, Math.min(32767, Math.round(buf[i] / peak * 0.9 * 32767))), i * 2);
  const hdr = Buffer.alloc(44);
  hdr.write('RIFF', 0); hdr.writeUInt32LE(36 + pcm.length, 4); hdr.write('WAVEfmt ', 8); hdr.writeUInt32LE(16, 16);
  hdr.writeUInt16LE(1, 20); hdr.writeUInt16LE(1, 22); hdr.writeUInt32LE(SR, 24); hdr.writeUInt32LE(SR * 2, 28);
  hdr.writeUInt16LE(2, 32); hdr.writeUInt16LE(16, 34); hdr.write('data', 36); hdr.writeUInt32LE(pcm.length, 40);
  fs.writeFileSync(`assets/songs/${song.id}.wav`, Buffer.concat([hdr, pcm]));
  const normal = notes.filter((n) => n.h === 0 || n.bar % 2 === 0 && false);
  const maps = { easy: notes.filter((n, i) => n.h === 0 && i % 2 === 0), normal: notes.filter((n) => n.h === 0), hard: notes };
  fs.writeFileSync(`assets/songs/${song.id}.json`, JSON.stringify({ id: song.id, title: song.title, bpm: song.bpm, maps: Object.fromEntries(Object.entries(maps).map(([k, v]) => [k, v.map((n) => [n.t, n.x, n.y])])) }));
  console.log(song.id, notes.length, 'notes', (total).toFixed(1) + 's');
}
