# source this on the Arrhenius login node (CPU PhysX + lavapipe rendering; see docs/contact_redistribution/HANDOFF.md)
source ~/venvs/opman/bin/activate
export PYTHONPATH=src
export VK_ICD_FILENAMES=/usr/share/vulkan/icd.d/lvp_icd.x86_64.json
export BDEX_RENDER_BACKEND=sapien_cpu
export BDEX_WORKERS=${BDEX_WORKERS:-16}
