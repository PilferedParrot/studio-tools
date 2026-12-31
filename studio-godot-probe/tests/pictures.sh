#!/bin/bash
set -eu
export VK_DRIVER_FILES=/usr/share/vulkan/icd.d/lvp_icd.json
export __EGL_VENDOR_LIBRARY_FILENAMES=/usr/share/glvnd/egl_vendor.d/50_mesa.json
test -f "$VK_DRIVER_FILES"
export XMODIFIERS=@im=none
export LIBGL_ALWAYS_SOFTWARE=1 LP_NUM_THREADS=1 PROBE_TEST_XVFB=1
exec xvfb-run -a -s "-screen 0 640x480x24 -extension GLX" python3 "$(dirname "$0")/pictures.py" "$@"
