import re, sys, pathlib
root = pathlib.Path(sys.argv[1])

# project.godot: mobile renderer + landscape + touch as mouse
p = root / 'project.godot'
s = p.read_text()
s = s.replace('config/features=PackedStringArray("4.7", "C#", "Forward Plus")',
              'config/features=PackedStringArray("4.7", "C#", "Mobile")')
s = s.rstrip('\n') + '''

[rendering]

renderer/rendering_method="mobile"
renderer/rendering_method.mobile="mobile"
'''
# the file already has a [rendering] section: merge by removing our duplicate header
s = s.replace('\n[rendering]\n\nrenderer/rendering_method="mobile"\nrenderer/rendering_method.mobile="mobile"\n', '')
s = s.replace('[rendering]\n', '[rendering]\n\nrenderer/rendering_method="mobile"\nrenderer/rendering_method.mobile="mobile"\n', 1)
s = s.replace('[display]\n', '[display]\n\nwindow/handheld/orientation=4\nwindow/stretch/mode="canvas_items"\nwindow/stretch/aspect="expand"\n', 1)
s = s.replace('[input_devices]\n', '[input_devices]\n\npointing/emulate_mouse_from_touch=true\n', 1)
p.write_text(s)

# export_presets.cfg: add an iOS preset that exports an Xcode project
p = root / 'export_presets.cfg'
s = p.read_text()
ios = '''
[preset.3]

name="iOS"
platform="iOS"
runnable=true
dedicated_server=false
custom_features=""
export_filter="all_resources"
include_filter="user/*"
exclude_filter=""
export_path=""
script_export_mode=2

[preset.3.options]

custom_template/debug=""
custom_template/release=""
architectures/arm64=true
application/app_store_team_id="ABCDE12345"
application/bundle_identifier="com.dreyy.rhythia"
application/short_version="0.2.0"
application/version="1"
application/min_ios_version="15.0"
application/targeted_device_family=2
application/export_project_only=true
user_data/accessible_from_files_app=true
user_data/accessible_from_itunes_sharing=true
'''
p.write_text(s.rstrip('\n') + '\n' + ios)
print('patched')
