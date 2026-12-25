import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { Pressable, StyleSheet, Text, View, useWindowDimensions, StatusBar } from 'react-native';
import { GestureHandlerRootView, Gesture, GestureDetector } from 'react-native-gesture-handler';
import { Canvas, Picture, Skia, matchFont } from '@shopify/react-native-skia';
import Animated, { runOnJS, useDerivedValue, useFrameCallback, useSharedValue } from 'react-native-reanimated';
import { createAudioPlayer, setAudioModeAsync } from 'expo-audio';
import * as Haptics from 'expo-haptics';

const SONGS = [
  { meta: require('./assets/songs/neon.json'), audio: require('./assets/songs/neon.wav') },
  { meta: require('./assets/songs/bloom.json'), audio: require('./assets/songs/bloom.wav') },
];
type Diff = 'easy' | 'normal' | 'hard';
type Stats = { score: number; perfect: number; good: number; miss: number; maxCombo: number; total: number };

const APPROACH = 0.9; // seconds a note is visible before it lands
const PERFECT = 0.055;
const GOOD = 0.115;
const LEAD_IN = 1.5;

export default function App() {
  const [screen, setScreen] = useState<'menu' | 'play' | 'result'>('menu');
  const [song, setSong] = useState(0);
  const [diff, setDiff] = useState<Diff>('normal');
  const [sens, setSens] = useState(1.5);
  const [offsetMs, setOffsetMs] = useState(0);
  const [stats, setStats] = useState<Stats | null>(null);

  useEffect(() => { setAudioModeAsync({ playsInSilentMode: true }).catch(() => {}); }, []);

  return (
    <GestureHandlerRootView style={styles.root}>
      <StatusBar hidden />
      {screen === 'menu' && (
        <Menu {...{ song, setSong, diff, setDiff, sens, setSens, offsetMs, setOffsetMs }} onPlay={() => setScreen('play')} />
      )}
      {screen === 'play' && (
        <Play
          key={`${song}-${diff}-${Date.now()}`}
          song={SONGS[song]}
          diff={diff}
          sens={sens}
          offset={offsetMs / 1000}
          onQuit={() => setScreen('menu')}
          onDone={(s: Stats) => { setStats(s); setScreen('result'); }}
        />
      )}
      {screen === 'result' && stats && (
        <Result stats={stats} onRetry={() => setScreen('play')} onMenu={() => setScreen('menu')} />
      )}
    </GestureHandlerRootView>
  );
}

function Btn({ label, onPress, active }: { label: string; onPress: () => void; active?: boolean }) {
  return (
    <Pressable onPress={onPress} style={[styles.btn, active && styles.btnOn]}>
      <Text style={[styles.btnText, active && { color: '#06121c' }]}>{label}</Text>
    </Pressable>
  );
}

function Menu(p: any) {
  return (
    <View style={styles.menu}>
      <Text style={styles.title}>PULSE GRID</Text>
      <Text style={styles.sub}>Slide your finger. Hover the glowing square on the beat.</Text>
      <Text style={styles.label}>Track</Text>
      <View style={styles.row}>{SONGS.map((s: any, i: number) => <Btn key={i} label={s.meta.title} active={p.song === i} onPress={() => p.setSong(i)} />)}</View>
      <Text style={styles.label}>Difficulty</Text>
      <View style={styles.row}>{(['easy', 'normal', 'hard'] as Diff[]).map((d) => <Btn key={d} label={d} active={p.diff === d} onPress={() => p.setDiff(d)} />)}</View>
      <Text style={styles.label}>Sensitivity {p.sens.toFixed(1)}</Text>
      <View style={styles.row}><Btn label="-" onPress={() => p.setSens(Math.max(0.6, +(p.sens - 0.2).toFixed(1)))} /><Btn label="+" onPress={() => p.setSens(Math.min(4, +(p.sens + 0.2).toFixed(1)))} /></View>
      <Text style={styles.label}>Audio offset {p.offsetMs} ms</Text>
      <View style={styles.row}><Btn label="-10" onPress={() => p.setOffsetMs(p.offsetMs - 10)} /><Btn label="+10" onPress={() => p.setOffsetMs(p.offsetMs + 10)} /></View>
      <Pressable onPress={p.onPlay} style={styles.play}><Text style={styles.playText}>PLAY</Text></Pressable>
    </View>
  );
}

function Result({ stats, onRetry, onMenu }: { stats: Stats; onRetry: () => void; onMenu: () => void }) {
  const acc = stats.total ? ((stats.perfect + stats.good * 0.6) / stats.total) * 100 : 0;
  return (
    <View style={styles.menu}>
      <Text style={styles.title}>{acc.toFixed(1)}%</Text>
      <Text style={styles.sub}>Score {stats.score}  ·  Max combo {stats.maxCombo}</Text>
      <Text style={styles.sub}>Perfect {stats.perfect}  Good {stats.good}  Miss {stats.miss}</Text>
      <View style={[styles.row, { marginTop: 30 }]}><Btn label="Retry" onPress={onRetry} active /><Btn label="Menu" onPress={onMenu} /></View>
    </View>
  );
}

function Play({ song, diff, sens, offset, onQuit, onDone }: any) {
  const { width, height } = useWindowDimensions();
  const notes: number[][] = song.meta.maps[diff];
  const n = notes.length;
  const lastT = notes[n - 1][0];

  const side = Math.min(width - 40, height * 0.58);
  const gx = (width - side) / 2;
  const gy = height * 0.2;
  const cell = side / 3;

  // times / cells packed for the UI thread
  const times = useMemo(() => notes.map((a) => a[0] + LEAD_IN), [notes]);
  const cx = useMemo(() => notes.map((a) => a[1]), [notes]);
  const cy = useMemo(() => notes.map((a) => a[2]), [notes]);

  const state = useSharedValue<number[]>(new Array(n).fill(0)); // 0 pending, 1 perfect, 2 good, 3 miss
  const flash = useSharedValue<number[]>(new Array(n).fill(-9)); // time of judgement for fx
  const cur = useSharedValue({ x: 1.5, y: 1.5 }); // cursor in grid units
  const score = useSharedValue(0);
  const combo = useSharedValue(0);
  const maxCombo = useSharedValue(0);
  const counts = useSharedValue({ p: 0, g: 0, m: 0 });
  const startStamp = useSharedValue(-1);
  const audioStarted = useSharedValue(false);
  const finished = useSharedValue(false);
  const songT = useSharedValue(-LEAD_IN - 1);
  const paused = useSharedValue(false);

  const player = useRef<any>(null);
  useEffect(() => {
    player.current = createAudioPlayer(song.audio);
    return () => { try { player.current?.remove(); } catch {} };
  }, []);

  const startAudio = useCallback(() => { try { player.current?.seekTo(0); player.current?.play(); } catch {} }, []);
  const tick = useCallback(() => { Haptics.impactAsync(Haptics.ImpactFeedbackStyle.Light).catch(() => {}); }, []);
  const finish = useCallback((s: Stats) => { try { player.current?.pause(); } catch {} onDone(s); }, [onDone]);

  useFrameCallback((fi) => {
    'worklet';
    if (paused.value || finished.value) return;
    if (startStamp.value < 0) startStamp.value = fi.timestamp;
    const t = (fi.timestamp - startStamp.value) / 1000 - 1; // 1s of silence before the clock hits 0
    if (!audioStarted.value && t >= 0) { audioStarted.value = true; runOnJS(startAudio)(); }
    // music time 0 == audio time 0; notes were offset by LEAD_IN so they land when the audio plays them
    const mt = t + offset;
    songT.value = mt;
    const cxu = cur.value.x, cyu = cur.value.y;
    const st = state.value;
    let changed = false;
    for (let i = 0; i < n; i++) {
      if (st[i] !== 0) continue;
      const noteT = times[i];
      const d = mt - noteT;
      if (d < -GOOD) break; // notes are sorted
      const inCell = Math.floor(cxu) === cx[i] && Math.floor(cyu) === cy[i];
      if (inCell && Math.abs(d) <= GOOD) {
        st[i] = Math.abs(d) <= PERFECT ? 1 : 2;
        if (st[i] === 1) counts.value = { ...counts.value, p: counts.value.p + 1 };
        else counts.value = { ...counts.value, g: counts.value.g + 1 };
        combo.value += 1;
        if (combo.value > maxCombo.value) maxCombo.value = combo.value;
        score.value += (st[i] === 1 ? 300 : 100) * (1 + Math.floor(combo.value / 10) * 0.1);
        flash.value[i] = mt;
        changed = true;
        runOnJS(tick)();
      } else if (d > GOOD) {
        st[i] = 3;
        counts.value = { ...counts.value, m: counts.value.m + 1 };
        combo.value = 0;
        flash.value[i] = mt;
        changed = true;
      }
    }
    if (changed) { state.value = st; flash.value = flash.value.slice(); }
    if (mt > lastT + LEAD_IN + 1.2 && !finished.value) {
      finished.value = true;
      runOnJS(finish)({ score: Math.round(score.value), perfect: counts.value.p, good: counts.value.g, miss: counts.value.m, maxCombo: maxCombo.value, total: n });
    }
  });

  const pan = Gesture.Pan()
    .minDistance(0)
    .onChange((e) => {
      'worklet';
      const k = sens / cell; // finger px -> grid units
      cur.value = {
        x: Math.max(0.02, Math.min(2.98, cur.value.x + e.changeX * k)),
        y: Math.max(0.02, Math.min(2.98, cur.value.y + e.changeY * k)),
      };
    });

  const font = useMemo(() => matchFont({ fontFamily: 'Helvetica', fontSize: 28, fontWeight: 'bold' }), []);
  const small = useMemo(() => matchFont({ fontFamily: 'Helvetica', fontSize: 16 }), []);

  const picture = useDerivedValue(() => {
    'worklet';
    const rec = Skia.PictureRecorder();
    const c = rec.beginRecording(Skia.XYWHRect(0, 0, width, height));
    const paint = Skia.Paint();
    const mt = songT.value;
    // backdrop pulse
    paint.setColor(Skia.Color('#070b14'));
    c.drawRect(Skia.XYWHRect(0, 0, width, height), paint);
    // grid cells
    paint.setStyle(1); paint.setStrokeWidth(2); paint.setColor(Skia.Color('#243357'));
    for (let r = 0; r < 3; r++) for (let q = 0; q < 3; q++) {
      c.drawRRect(Skia.RRectXY(Skia.XYWHRect(gx + q * cell + 5, gy + r * cell + 5, cell - 10, cell - 10), 14, 14), paint);
    }
    // notes
    const st = state.value, fl = flash.value;
    for (let i = 0; i < n; i++) {
      const dt = times[i] - mt; // seconds until the note lands
      const s = st[i];
      if (s === 0 && dt > APPROACH) break;
      const x0 = gx + cx[i] * cell, y0 = gy + cy[i] * cell;
      if (s === 0) {
        const p = 1 - dt / APPROACH; // 0 far -> 1 landed
        const e = p * p;
        paint.setStyle(0); paint.setColor(Skia.Color('#3de1ff')); paint.setAlphaf(0.15 + 0.5 * e);
        c.drawRRect(Skia.RRectXY(Skia.XYWHRect(x0 + 10, y0 + 10, cell - 20, cell - 20), 12, 12), paint);
        paint.setStyle(1); paint.setStrokeWidth(4); paint.setAlphaf(0.9);
        const grow = 1 + (1 - e) * 1.6;
        const sz = (cell - 20) * grow;
        c.drawRRect(Skia.RRectXY(Skia.XYWHRect(x0 + cell / 2 - sz / 2, y0 + cell / 2 - sz / 2, sz, sz), 12 * grow, 12 * grow), paint);
        paint.setAlphaf(1);
      } else {
        const age = mt - fl[i];
        if (age < 0.35) {
          const a = 1 - age / 0.35;
          paint.setStyle(0);
          paint.setColor(Skia.Color(s === 1 ? '#ffe45e' : s === 2 ? '#7dff9b' : '#ff4d6d'));
          paint.setAlphaf(a * 0.8);
          const g = (cell - 20) * (1 + age * 1.2);
          c.drawRRect(Skia.RRectXY(Skia.XYWHRect(x0 + cell / 2 - g / 2, y0 + cell / 2 - g / 2, g, g), 12, 12), paint);
          paint.setAlphaf(1);
        }
      }
    }
    // cursor
    const px = gx + cur.value.x * cell, py = gy + cur.value.y * cell;
    paint.setStyle(0); paint.setColor(Skia.Color('#ffffff')); paint.setAlphaf(0.25);
    c.drawCircle(px, py, 26, paint);
    paint.setAlphaf(1);
    c.drawCircle(px, py, 9, paint);
    // hud
    paint.setColor(Skia.Color('#e8f0ff'));
    c.drawText(String(Math.round(score.value)), 24, 56, paint, font);
    if (combo.value > 1) c.drawText(`${combo.value}x`, 24, 90, paint, font);
    // progress bar
    paint.setColor(Skia.Color('#243357'));
    c.drawRect(Skia.XYWHRect(0, 0, width, 4), paint);
    paint.setColor(Skia.Color('#3de1ff'));
    c.drawRect(Skia.XYWHRect(0, 0, width * Math.max(0, Math.min(1, (mt - LEAD_IN) / lastT)), 4), paint);
    paint.setColor(Skia.Color('#6f7fa8'));
    c.drawText('slide anywhere to move  ·  hold two fingers = pause', 24, height - 40, paint, small);
    return rec.finishRecordingAsPicture();
  });

  const twoFinger = Gesture.Tap().minPointers(2).onEnd(() => { 'worklet'; runOnJS(onQuit)(); });

  return (
    <GestureDetector gesture={Gesture.Simultaneous(pan, twoFinger)}>
      <Animated.View style={styles.root}>
        <Canvas style={{ flex: 1 }}>
          <Picture picture={picture} />
        </Canvas>
      </Animated.View>
    </GestureDetector>
  );
}

const styles = StyleSheet.create({
  root: { flex: 1, backgroundColor: '#070b14' },
  menu: { flex: 1, backgroundColor: '#070b14', padding: 24, justifyContent: 'center' },
  title: { color: '#3de1ff', fontSize: 44, fontWeight: '900', letterSpacing: 3, marginBottom: 6 },
  sub: { color: '#9fb0d8', fontSize: 15, marginBottom: 14 },
  label: { color: '#6f7fa8', marginTop: 14, marginBottom: 8, fontSize: 13, textTransform: 'uppercase', letterSpacing: 1 },
  row: { flexDirection: 'row', gap: 10, flexWrap: 'wrap' },
  btn: { borderWidth: 1, borderColor: '#3de1ff', paddingVertical: 10, paddingHorizontal: 16, borderRadius: 10 },
  btnOn: { backgroundColor: '#3de1ff' },
  btnText: { color: '#3de1ff', fontWeight: '700', textTransform: 'capitalize' },
  play: { marginTop: 34, backgroundColor: '#ffe45e', borderRadius: 14, paddingVertical: 16, alignItems: 'center' },
  playText: { fontSize: 22, fontWeight: '900', color: '#1a1400', letterSpacing: 4 },
});
