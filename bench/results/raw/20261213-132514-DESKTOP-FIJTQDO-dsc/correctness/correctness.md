# Correctness report

Created 2026-12-13T13:17:30Z on DESKTOP-FIJTQDO; overall: **pass**.

## Simulator results vs BASE

| trace | config | status | detail |
|---|---|---|---|
| allreduce_rd-p64-n1e6-inferred | BASE | pass | reference |
| allreduce_rd-p64-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| allreduce_rd-p64-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | BASE | pass | reference |
| allreduce_ring-p64-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | BASE | pass | reference |
| alltoall-p64-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | BASE | pass | reference |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | BASE | pass | reference |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | BASE | pass | reference |
| atlahs_grok_32-p32-n4.0616e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_grok_32-p32-n4.0616e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | BASE | pass | reference |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | BASE | pass | reference |
| atlahs_icon_64-p64-n3.09815e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_icon_64-p64-n3.09815e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | BASE | pass | reference |
| atlahs_lammps_64-p64-n1.01853e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_lammps_64-p64-n1.01853e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | BASE | pass | reference |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | BASE | pass | reference |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | BASE | pass | reference |
| atlahs_milc_32-p32-n1.05539e7-inferred | DSC-interp | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_milc_32-p32-n1.05539e7-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_mmada_8_rt-p2-n1.91708e6-inferred | – | no_simulator_configs | |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | BASE | pass | reference |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | DSC-interp | pass | identical to BASE |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | BASE | pass | reference |
| atlahs_openmx_32-p32-n1.38822e6-inferred | DSC-interp | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | DSC-legacyfile | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | DSC-mainfile-interp | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | DSC-offset-interp | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | DSC-spec-warm | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | MAIN-interp | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | MAIN-legacyfile | pass | identical to BASE |
| atlahs_openmx_32-p32-n1.38822e6-inferred | MAIN-spec-warm | pass | identical to BASE |
| atlahs_vllm_8_rt-p2-n2.31767e6-inferred | – | no_simulator_configs | |
| dp_nccl-p16-n1e6-inferred | BASE | pass | reference |
| dp_nccl-p16-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| dp_nccl-p16-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | BASE | pass | reference |
| dp_nccl-p64-n1e7-inferred | DSC-interp | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | DSC-legacyfile | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | DSC-mainfile-interp | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | DSC-offset-interp | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | DSC-spec-warm | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | MAIN-legacyfile | pass | identical to BASE |
| dp_nccl-p64-n1e7-inferred | MAIN-spec-warm | pass | identical to BASE |
| moe_alltoall-p32-n1e6-inferred | BASE | pass | reference |
| moe_alltoall-p32-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| moe_alltoall-p32-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | BASE | pass | reference |
| pipeline_1f1b-p16-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | BASE | pass | reference |
| stencil3d-p32768-n1e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | DSC-legacyfile | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | DSC-mainfile-interp | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | DSC-offset-interp | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | DSC-spec-warm | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | MAIN-legacyfile | pass | identical to BASE |
| stencil3d-p32768-n1e7-inferred | MAIN-spec-warm | pass | identical to BASE |
| stencil3d-p4096-n1e7-inferred | BASE | pass | reference |
| stencil3d-p4096-n1e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p4096-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| stencil3d-p512-n1e7-inferred | BASE | pass | reference |
| stencil3d-p512-n1e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p512-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| stencil3d-p64-n1e5-inferred | BASE | pass | reference |
| stencil3d-p64-n1e5-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | BASE | pass | reference |
| stencil3d-p64-n1e6-custom | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | BASE | pass | reference |
| stencil3d-p64-n1e6-inferred | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | BASE | pass | reference |
| stencil3d-p64-n1e6-wide | DSC-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | DSC-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | DSC-mainfile-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | DSC-offset-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | DSC-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | MAIN-interp | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | MAIN-legacyfile | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | MAIN-spec-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | BASE | pass | reference |
| stencil3d-p64-n1e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | DSC-legacyfile | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | DSC-mainfile-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | DSC-offset-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | DSC-spec-warm | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | MAIN-interp | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | MAIN-legacyfile | pass | identical to BASE |
| stencil3d-p64-n1e7-inferred | MAIN-spec-warm | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | BASE | pass | reference |
| stencil3d-p64-n5e7-inferred | DSC-interp | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | MAIN-interp | pass | identical to BASE |

## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master

| trace | writer | identical to |
|---|---|---|
| allreduce_rd-p64-n1e6-inferred | dsc-parse-each-pass-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-parse-once-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-cpu-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-disk-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-gpu-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | main-sd-t4 | allreduce_rd-p64-n1e6-inferred.sd.bin: yes |
| allreduce_rd-p64-n1e6-inferred | master-legacy | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | omp-legacy-t4 | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | omp-sd-t4 | allreduce_rd-p64-n1e6-inferred.sd.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-parse-each-pass-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-parse-once-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-cpu-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-disk-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-gpu-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | main-sd-t4 | allreduce_ring-p64-n1e6-inferred.sd.bin: yes |
| allreduce_ring-p64-n1e6-inferred | master-legacy | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | omp-legacy-t4 | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | omp-sd-t4 | allreduce_ring-p64-n1e6-inferred.sd.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-parse-each-pass-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-parse-once-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-cpu-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-disk-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-gpu-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | main-sd-t4 | alltoall-p64-n1e6-inferred.sd.bin: yes |
| alltoall-p64-n1e6-inferred | master-legacy | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | omp-legacy-t4 | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | omp-sd-t4 | alltoall-p64-n1e6-inferred.sd.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-parse-each-pass-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-parse-once-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-cpu-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-disk-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-gpu-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | main-sd-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.sd.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | master-legacy | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | omp-legacy-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | omp-sd-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.sd.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-each-pass-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-once-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-cpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-disk-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-gpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | main-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | master-legacy | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-legacy-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-parse-each-pass-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-parse-once-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-cpu-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-disk-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-gpu-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | main-sd-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.sd.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | master-legacy | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | omp-legacy-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | omp-sd-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.sd.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-parse-each-pass-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-parse-once-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-cpu-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-disk-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-gpu-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | main-sd-t4 | dp_nccl-p16-n1e6-inferred.sd.bin: yes |
| dp_nccl-p16-n1e6-inferred | master-legacy | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | omp-legacy-t4 | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | omp-sd-t4 | dp_nccl-p16-n1e6-inferred.sd.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-parse-each-pass-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-parse-once-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-cpu-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-disk-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-gpu-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | main-sd-t4 | moe_alltoall-p32-n1e6-inferred.sd.bin: yes |
| moe_alltoall-p32-n1e6-inferred | master-legacy | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | omp-legacy-t4 | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | omp-sd-t4 | moe_alltoall-p32-n1e6-inferred.sd.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-parse-each-pass-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-parse-once-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-cpu-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-disk-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-gpu-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | main-sd-t4 | pipeline_1f1b-p16-n1e6-inferred.sd.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | master-legacy | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | omp-legacy-t4 | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | omp-sd-t4 | pipeline_1f1b-p16-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-parse-each-pass-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-parse-once-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-cpu-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-disk-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-gpu-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | main-sd-t4 | stencil3d-p64-n1e5-inferred.sd.bin: yes |
| stencil3d-p64-n1e5-inferred | master-legacy | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | omp-legacy-t4 | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | omp-sd-t4 | stencil3d-p64-n1e5-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-parse-once-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-disk-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | main-sd-t4 | stencil3d-p64-n1e6-custom.sd.bin: yes |
| stencil3d-p64-n1e6-custom | master-legacy | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | omp-legacy-t4 | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | omp-sd-t4 | stencil3d-p64-n1e6-custom.sd.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-parse-once-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-disk-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | main-sd-t4 | stencil3d-p64-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-inferred | master-legacy | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | omp-legacy-t4 | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | omp-sd-t4 | stencil3d-p64-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-parse-once-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-disk-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | main-sd-t4 | stencil3d-p64-n1e6-wide.sd.bin: yes |
| stencil3d-p64-n1e6-wide | master-legacy | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | omp-legacy-t4 | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | omp-sd-t4 | stencil3d-p64-n1e6-wide.sd.bin: yes |

## Validation-failure tests

| test | expected | exit | result | output |
|---|---|---|---|---|
| missing required custom field gpu_id is rejected at load time | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin","field":"gpu_id","accepted":` |
| legacy trace has no custom fields: gpu_id rejected | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin","field":"gpu_id","accept` |
| present custom field gpu_id is accepted | success | 0 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench/traces/stencil3d-p64-n1e6-custom.sd.bin","field":"gpu_id","accepted":true,"error":` |
| txt2bin --format legacy rejects: cpu 256 exceeds the 8-bit cpu field | failure | 1 | pass | `txt2bin: Legacy cpu exceeds 255` |
| txt2bin --format self-describing rejects: cpu 256 exceeds the 8-bit cpu field | failure | 1 | pass | `txt2bin: Legacy cpu exceeds 255` |
| (upstream txt2bin, informational) cpu 256 exceeds the 8-bit cpu field | success | 0 | info | `` |
| txt2bin --format legacy rejects: tag 2^32 exceeds the 32-bit tag field | failure | 1 | pass | `txt2bin: Legacy tag exceeds uint32_t` |
| txt2bin --format self-describing rejects: tag 2^32 exceeds the 32-bit tag field | failure | 1 | pass | `txt2bin: Legacy tag exceeds uint32_t` |
| (upstream txt2bin, informational) tag 2^32 exceeds the 32-bit tag field | success | 0 | info | `` |
| txt2bin --format legacy rejects: peer outside num_ranks | failure | 1 | pass | `txt2bin: Peer is outside num_ranks` |
| txt2bin --format self-describing rejects: peer outside num_ranks | failure | 1 | pass | `txt2bin: Peer is outside num_ranks` |
| (upstream txt2bin, informational) peer outside num_ranks | success | 0 | info | `` |
| txt2bin --format self-describing rejects: custom unsigned value 2^64 exceeds uint64 | failure | 1 | pass | `txt2bin: Invalid unsigned value for 'gpu_id'` |
| txt2bin --format self-describing rejects: negative value for an unsigned custom field | failure | 1 | pass | `txt2bin: Invalid unsigned value for 'gpu_id'` |
| txt2bin --format self-describing rejects: declared custom field missing on an operation | failure | 1 | pass | `txt2bin: Missing custom field 'gpu_id' on operation 'l1'` |
| NEW rejects a truncated self-describing trace | failure | 1 | pass | `LogGOPSim: Truncated node records` |
| NEW rejects an unknown format | failure | 1 | pass | `LogGOPSim: Unrecognized schedule format` |
| BASE --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (18 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| BASE: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `This is serialized goal schedule was invalidated by a prior simulation run!` |
| NEW --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 4 (18 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=4, S=65535 PERFORMANCE:` |
| NEW: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `LogGOPSim: Schedule was invalidated by a prior simulation run` |
