# Correctness report

Created 2026-12-30T10:57:57Z on DESKTOP-FIJTQDO; overall: **pass**.

## Traces excluded from simulation

none

## Simulator results vs BASE

| trace | config | status | detail |
|---|---|---|---|
| allreduce_rd-p64-n1e6-inferred | BASE | pass | reference |
| allreduce_rd-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| allreduce_rd-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| allreduce_rd-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| allreduce_rd-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | BASE | pass | reference |
| allreduce_ring-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| allreduce_ring-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | BASE | pass | reference |
| alltoall-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| alltoall-p64-n1e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | BASE | pass | reference |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | BASE | pass | reference |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | BASE | pass | reference |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_grok_32-p32-n4.0616e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | BASE | pass | reference |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_hpcg_32-p32-n4.09482e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | BASE | pass | reference |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | READBITS-new | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | READBITS-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder auto | pass | checksum as upstream's reader |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder jit | pass | checksum as upstream's reader |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder legacy | pass | checksum as upstream's reader |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder orc | pass | checksum as upstream's reader |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder plan | pass | checksum as upstream's reader |
| atlahs_icon_64-p64-n3.09815e6-inferred | decoder upstream | pass | checksum as upstream's reader |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | BASE | pass | reference |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_lammps_64-p64-n1.01853e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | BASE | pass | reference |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | READBITS-new | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | READBITS-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder auto | pass | checksum as upstream's reader |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder jit | pass | checksum as upstream's reader |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder legacy | pass | checksum as upstream's reader |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder orc | pass | checksum as upstream's reader |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder plan | pass | checksum as upstream's reader |
| atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | decoder upstream | pass | checksum as upstream's reader |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | BASE | pass | reference |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_lulesh_27-p27-n3.88218e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | BASE | pass | reference |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_milc_32-p32-n1.05539e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_mmada_8_rt-p2-n1.91708e6-inferred | – | no_simulator_configs | |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | BASE | pass | reference |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder auto | pass | checksum as upstream's reader |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder jit | pass | checksum as upstream's reader |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder legacy | pass | checksum as upstream's reader |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder orc | pass | checksum as upstream's reader |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder plan | pass | checksum as upstream's reader |
| atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | decoder upstream | pass | checksum as upstream's reader |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | BASE | pass | reference |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| atlahs_openmx_32-p32-n1.38822e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| atlahs_vllm_8_rt-p2-n2.31767e6-inferred | – | no_simulator_configs | |
| dp_nccl-p16-n1e6-inferred | BASE | pass | reference |
| dp_nccl-p16-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p16-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p16-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p16-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | BASE | pass | reference |
| dp_nccl-p64-n1e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| dp_nccl-p64-n1e7-inferred | decoder auto | pass | checksum as upstream's reader |
| dp_nccl-p64-n1e7-inferred | decoder jit | pass | checksum as upstream's reader |
| dp_nccl-p64-n1e7-inferred | decoder legacy | pass | checksum as upstream's reader |
| dp_nccl-p64-n1e7-inferred | decoder orc | pass | checksum as upstream's reader |
| dp_nccl-p64-n1e7-inferred | decoder plan | pass | checksum as upstream's reader |
| dp_nccl-p64-n1e7-inferred | decoder upstream | pass | checksum as upstream's reader |
| moe_alltoall-p32-n1e6-inferred | BASE | pass | reference |
| moe_alltoall-p32-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| moe_alltoall-p32-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| moe_alltoall-p32-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| moe_alltoall-p32-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | BASE | pass | reference |
| pipeline_1f1b-p16-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| pipeline_1f1b-p16-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | BASE | pass | reference |
| stencil3d-p32768-n1e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p32768-n1e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p4096-n1e7-inferred | BASE | pass | reference |
| stencil3d-p4096-n1e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p4096-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p4096-n1e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p4096-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p512-n1e7-inferred | BASE | pass | reference |
| stencil3d-p512-n1e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p512-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p512-n1e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p512-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | BASE | pass | reference |
| stencil3d-p64-n1e4-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e4-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | BASE | pass | reference |
| stencil3d-p64-n1e5-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e5-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | BASE | pass | reference |
| stencil3d-p64-n1e6-custom | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-custom | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | BASE | pass | reference |
| stencil3d-p64-n1e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | READBITS-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-inferred | READBITS-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | BASE | pass | reference |
| stencil3d-p64-n1e6-wide | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e6-wide | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noall-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noall-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-nogroup-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-nogroup-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noheap-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noheap-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noprefetch-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | ABL-noprefetch-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | BASE | pass | reference |
| stencil3d-p64-n1e7-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-legacy-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | READBITS-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | READBITS-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n1e7-inferred | decoder auto | pass | checksum as upstream's reader |
| stencil3d-p64-n1e7-inferred | decoder jit | pass | checksum as upstream's reader |
| stencil3d-p64-n1e7-inferred | decoder legacy | pass | checksum as upstream's reader |
| stencil3d-p64-n1e7-inferred | decoder orc | pass | checksum as upstream's reader |
| stencil3d-p64-n1e7-inferred | decoder plan | pass | checksum as upstream's reader |
| stencil3d-p64-n1e7-inferred | decoder upstream | pass | checksum as upstream's reader |
| stencil3d-p64-n1e8-inferred | BASE | pass | reference |
| stencil3d-p64-n1e8-inferred | FINAL-legacy | pass | identical to BASE |
| stencil3d-p64-n1e8-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| stencil3d-p64-n1e8-inferred | FINAL-new | pass | identical to BASE |
| stencil3d-p64-n1e8-inferred | FINAL-new-lazy | pass | identical to BASE |
| stencil3d-p64-n1e8-inferred | FINAL-new-plan-lazy | pass | identical to BASE |
| stencil3d-p64-n2e6-inferred | BASE | pass | reference |
| stencil3d-p64-n2e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e6-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e6-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e6-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n2e7-inferred | BASE | pass | reference |
| stencil3d-p64-n2e7-inferred | FINAL-legacy | pass | identical to BASE |
| stencil3d-p64-n2e7-inferred | FINAL-new | pass | identical to BASE |
| stencil3d-p64-n2e7-inferred | FINAL-new-jit-cold | pass | identical to BASE |
| stencil3d-p64-n2e7-inferred | FINAL-new-jit-warm | pass | identical to BASE |
| stencil3d-p64-n2e7-inferred | FINAL-new-orc | pass | identical to BASE |
| stencil3d-p64-n2e7-inferred | FINAL-new-plan | pass | identical to BASE |
| stencil3d-p64-n5e6-inferred | BASE | pass | reference |
| stencil3d-p64-n5e6-inferred | FINAL-legacy | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e6-inferred | FINAL-new | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e6-inferred | FINAL-new-jit-cold | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e6-inferred | FINAL-new-jit-warm | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e6-inferred | FINAL-new-orc | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e6-inferred | FINAL-new-plan | pass | identical to BASE incl. -V timeline |
| stencil3d-p64-n5e7-inferred | BASE | pass | reference |
| stencil3d-p64-n5e7-inferred | FINAL-legacy | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | FINAL-legacy-lazy | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | FINAL-new | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | FINAL-new-lazy | pass | identical to BASE |
| stencil3d-p64-n5e7-inferred | FINAL-new-plan-lazy | pass | identical to BASE |

## Byte identity of legacy/self-describing files written by NEW/omp vs BASE/master

| trace | writer | identical to |
|---|---|---|
| allreduce_rd-p64-n1e6-inferred | dsc-parse-each-pass-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-parse-once-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-cpu-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-disk-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | dsc-scan-gpu-t4 | allreduce_rd-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-auto-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-auto-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-legacy-t1 | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-legacy-t8 | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-parse-each-pass-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-parse-each-pass-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-parse-once-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-parse-once-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-cpu-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-cpu-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-disk-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-disk-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-gpu-t1 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | final-scan-gpu-t8 | allreduce_rd-p64-n1e6-inferred.final.bin: yes |
| allreduce_rd-p64-n1e6-inferred | main-sd-t4 | allreduce_rd-p64-n1e6-inferred.sd.bin: yes |
| allreduce_rd-p64-n1e6-inferred | master-legacy | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | omp-legacy-t4 | allreduce_rd-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_rd-p64-n1e6-inferred | omp-sd-t4 | allreduce_rd-p64-n1e6-inferred.sd.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-parse-each-pass-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-parse-once-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-cpu-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-disk-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | dsc-scan-gpu-t4 | allreduce_ring-p64-n1e6-inferred.dsc.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-auto-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-auto-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-legacy-t1 | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-legacy-t8 | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-parse-each-pass-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-parse-each-pass-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-parse-once-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-parse-once-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-cpu-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-cpu-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-disk-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-disk-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-gpu-t1 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | final-scan-gpu-t8 | allreduce_ring-p64-n1e6-inferred.final.bin: yes |
| allreduce_ring-p64-n1e6-inferred | main-sd-t4 | allreduce_ring-p64-n1e6-inferred.sd.bin: yes |
| allreduce_ring-p64-n1e6-inferred | master-legacy | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | omp-legacy-t4 | allreduce_ring-p64-n1e6-inferred.legacy.bin: yes |
| allreduce_ring-p64-n1e6-inferred | omp-sd-t4 | allreduce_ring-p64-n1e6-inferred.sd.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-parse-each-pass-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-parse-once-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-cpu-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-disk-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | dsc-scan-gpu-t4 | alltoall-p64-n1e6-inferred.dsc.bin: yes |
| alltoall-p64-n1e6-inferred | final-auto-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-auto-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-legacy-t1 | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | final-legacy-t8 | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | final-parse-each-pass-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-parse-each-pass-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-parse-once-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-parse-once-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-cpu-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-cpu-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-disk-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-disk-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-gpu-t1 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | final-scan-gpu-t8 | alltoall-p64-n1e6-inferred.final.bin: yes |
| alltoall-p64-n1e6-inferred | main-sd-t4 | alltoall-p64-n1e6-inferred.sd.bin: yes |
| alltoall-p64-n1e6-inferred | master-legacy | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | omp-legacy-t4 | alltoall-p64-n1e6-inferred.legacy.bin: yes |
| alltoall-p64-n1e6-inferred | omp-sd-t4 | alltoall-p64-n1e6-inferred.sd.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-parse-each-pass-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-parse-once-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-cpu-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-disk-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | dsc-scan-gpu-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.dsc.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-auto-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-auto-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-legacy-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-legacy-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-parse-each-pass-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-parse-each-pass-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-parse-once-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-parse-once-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-cpu-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-cpu-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-disk-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-disk-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-gpu-t1 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | final-scan-gpu-t8 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.final.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | main-sd-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.sd.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | master-legacy | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | omp-legacy-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.legacy.bin: yes |
| atlahs_cloverleaf_8-p8-n1.32846e5-inferred | omp-sd-t4 | atlahs_cloverleaf_8-p8-n1.32846e5-inferred.sd.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-each-pass-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-parse-once-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-cpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-disk-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | dsc-scan-gpu-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.dsc.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-auto-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-auto-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-legacy-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-legacy-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-parse-each-pass-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-parse-each-pass-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-parse-once-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-parse-once-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-cpu-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-cpu-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-disk-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-disk-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-gpu-t1 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | final-scan-gpu-t8 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.final.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | main-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | master-legacy | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-legacy-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.legacy.bin: yes |
| atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | omp-sd-t4 | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred.sd.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-parse-each-pass-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-parse-once-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-cpu-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-disk-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | dsc-scan-gpu-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.dsc.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-auto-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-auto-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-legacy-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-legacy-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-parse-each-pass-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-parse-each-pass-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-parse-once-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-parse-once-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-cpu-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-cpu-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-disk-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-disk-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-gpu-t1 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | final-scan-gpu-t8 | atlahs_lammps_64-p64-n1.01853e6-inferred.final.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | main-sd-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.sd.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | master-legacy | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | omp-legacy-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.legacy.bin: yes |
| atlahs_lammps_64-p64-n1.01853e6-inferred | omp-sd-t4 | atlahs_lammps_64-p64-n1.01853e6-inferred.sd.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-parse-each-pass-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-parse-once-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-cpu-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-disk-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | dsc-scan-gpu-t4 | dp_nccl-p16-n1e6-inferred.dsc.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-auto-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-auto-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-legacy-t1 | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-legacy-t8 | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-parse-each-pass-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-parse-each-pass-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-parse-once-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-parse-once-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-cpu-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-cpu-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-disk-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-disk-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-gpu-t1 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | final-scan-gpu-t8 | dp_nccl-p16-n1e6-inferred.final.bin: yes |
| dp_nccl-p16-n1e6-inferred | main-sd-t4 | dp_nccl-p16-n1e6-inferred.sd.bin: yes |
| dp_nccl-p16-n1e6-inferred | master-legacy | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | omp-legacy-t4 | dp_nccl-p16-n1e6-inferred.legacy.bin: yes |
| dp_nccl-p16-n1e6-inferred | omp-sd-t4 | dp_nccl-p16-n1e6-inferred.sd.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-parse-each-pass-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-parse-once-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-cpu-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-disk-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | dsc-scan-gpu-t4 | moe_alltoall-p32-n1e6-inferred.dsc.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-auto-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-auto-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-legacy-t1 | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-legacy-t8 | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-parse-each-pass-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-parse-each-pass-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-parse-once-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-parse-once-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-cpu-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-cpu-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-disk-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-disk-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-gpu-t1 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | final-scan-gpu-t8 | moe_alltoall-p32-n1e6-inferred.final.bin: yes |
| moe_alltoall-p32-n1e6-inferred | main-sd-t4 | moe_alltoall-p32-n1e6-inferred.sd.bin: yes |
| moe_alltoall-p32-n1e6-inferred | master-legacy | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | omp-legacy-t4 | moe_alltoall-p32-n1e6-inferred.legacy.bin: yes |
| moe_alltoall-p32-n1e6-inferred | omp-sd-t4 | moe_alltoall-p32-n1e6-inferred.sd.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-parse-each-pass-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-parse-once-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-cpu-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-disk-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | dsc-scan-gpu-t4 | pipeline_1f1b-p16-n1e6-inferred.dsc.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-auto-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-auto-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-legacy-t1 | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-legacy-t8 | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-parse-each-pass-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-parse-each-pass-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-parse-once-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-parse-once-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-cpu-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-cpu-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-disk-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-disk-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-gpu-t1 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | final-scan-gpu-t8 | pipeline_1f1b-p16-n1e6-inferred.final.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | main-sd-t4 | pipeline_1f1b-p16-n1e6-inferred.sd.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | master-legacy | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | omp-legacy-t4 | pipeline_1f1b-p16-n1e6-inferred.legacy.bin: yes |
| pipeline_1f1b-p16-n1e6-inferred | omp-sd-t4 | pipeline_1f1b-p16-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e4-inferred | final-auto-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-auto-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-legacy-t1 | stencil3d-p64-n1e4-inferred.legacy.bin: yes |
| stencil3d-p64-n1e4-inferred | final-legacy-t8 | stencil3d-p64-n1e4-inferred.legacy.bin: yes |
| stencil3d-p64-n1e4-inferred | final-parse-each-pass-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-parse-each-pass-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-parse-once-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-parse-once-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-cpu-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-cpu-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-disk-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-disk-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-gpu-t1 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e4-inferred | final-scan-gpu-t8 | stencil3d-p64-n1e4-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-parse-each-pass-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-parse-once-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-cpu-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-disk-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | dsc-scan-gpu-t4 | stencil3d-p64-n1e5-inferred.dsc.bin: yes |
| stencil3d-p64-n1e5-inferred | final-auto-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-auto-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-legacy-t1 | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | final-legacy-t8 | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | final-parse-each-pass-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-parse-each-pass-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-parse-once-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-parse-once-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-cpu-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-cpu-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-disk-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-disk-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-gpu-t1 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | final-scan-gpu-t8 | stencil3d-p64-n1e5-inferred.final.bin: yes |
| stencil3d-p64-n1e5-inferred | main-sd-t4 | stencil3d-p64-n1e5-inferred.sd.bin: yes |
| stencil3d-p64-n1e5-inferred | master-legacy | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | omp-legacy-t4 | stencil3d-p64-n1e5-inferred.legacy.bin: yes |
| stencil3d-p64-n1e5-inferred | omp-sd-t4 | stencil3d-p64-n1e5-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-parse-once-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-disk-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-custom.dsc.bin: yes |
| stencil3d-p64-n1e6-custom | final-auto-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-auto-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-legacy-t1 | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | final-legacy-t8 | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | final-parse-each-pass-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-parse-each-pass-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-parse-once-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-parse-once-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-cpu-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-cpu-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-disk-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-disk-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-gpu-t1 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | final-scan-gpu-t8 | stencil3d-p64-n1e6-custom.final.bin: yes |
| stencil3d-p64-n1e6-custom | main-sd-t4 | stencil3d-p64-n1e6-custom.sd.bin: yes |
| stencil3d-p64-n1e6-custom | master-legacy | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | omp-legacy-t4 | stencil3d-p64-n1e6-custom.legacy.bin: yes |
| stencil3d-p64-n1e6-custom | omp-sd-t4 | stencil3d-p64-n1e6-custom.sd.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-parse-once-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-disk-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-inferred.dsc.bin: yes |
| stencil3d-p64-n1e6-inferred | final-auto-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-auto-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-legacy-t1 | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | final-legacy-t8 | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | final-parse-each-pass-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-parse-each-pass-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-parse-once-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-parse-once-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-cpu-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-cpu-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-disk-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-disk-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-gpu-t1 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | final-scan-gpu-t8 | stencil3d-p64-n1e6-inferred.final.bin: yes |
| stencil3d-p64-n1e6-inferred | main-sd-t4 | stencil3d-p64-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-inferred | master-legacy | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | omp-legacy-t4 | stencil3d-p64-n1e6-inferred.legacy.bin: yes |
| stencil3d-p64-n1e6-inferred | omp-sd-t4 | stencil3d-p64-n1e6-inferred.sd.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-parse-each-pass-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-parse-once-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-cpu-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-disk-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | dsc-scan-gpu-t4 | stencil3d-p64-n1e6-wide.dsc.bin: yes |
| stencil3d-p64-n1e6-wide | final-auto-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-auto-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-legacy-t1 | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | final-legacy-t8 | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | final-parse-each-pass-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-parse-each-pass-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-parse-once-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-parse-once-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-cpu-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-cpu-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-disk-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-disk-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-gpu-t1 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | final-scan-gpu-t8 | stencil3d-p64-n1e6-wide.final.bin: yes |
| stencil3d-p64-n1e6-wide | main-sd-t4 | stencil3d-p64-n1e6-wide.sd.bin: yes |
| stencil3d-p64-n1e6-wide | master-legacy | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | omp-legacy-t4 | stencil3d-p64-n1e6-wide.legacy.bin: yes |
| stencil3d-p64-n1e6-wide | omp-sd-t4 | stencil3d-p64-n1e6-wide.sd.bin: yes |

## Validation-failure tests

| test | expected | exit | result | output |
|---|---|---|---|---|
| missing required custom field gpu_id is rejected at load time | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench-final/traces/stencil3d-p64-n1e4-inferred.final.bin","field":"gpu_id","accepted":fa` |
| legacy trace has no custom fields: gpu_id rejected | failure | 3 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench-final/traces/stencil3d-p64-n1e4-inferred.legacy.bin","field":"gpu_id","accepted":f` |
| present custom field gpu_id is accepted | success | 0 | pass | `{"tool":"decode_bench_micro","mode":"require","trace":"/home/joshua/lgs-bench-final/traces/stencil3d-p64-n1e6-custom.final.bin","field":"gpu_id","accepted":true` |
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
| BASE legacy: an unmatched receive prints 'queue on host' (exit status 0) | success | 0 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW legacy: an unmatched receive prints 'queue on host' (exit status 1) | failure | 1 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW self-describing: an unmatched receive prints 'queue on host' (exit status 1) | failure | 1 | pass | `LogGP network backend; size: 2 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=2, S=65535 PERFORMANCE: Processes: 2 	 Events: 2 	 Time: 0 s 	 Speed: inf ev` |
| NEW rejects a truncated self-describing trace | failure | 1 | pass | `LogGOPSim: Truncated rank table` |
| NEW rejects an unknown format | failure | 1 | pass | `LogGOPSim: Unrecognized schedule format` |
| BASE --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 64 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=64, S=65535 PERFORMANCE` |
| BASE: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `This is serialized goal schedule was invalidated by a prior simulation run!` |
| NEW --save-mem run on a copy succeeds | success | 0 | pass | `The schedule will be invalid after this simulation! LogGP network backend; size: 64 (1 CPUs, 1 NICs); L=2500, o=1500 g=1000, G=6, O=0, P=64, S=65535 PERFORMANCE` |
| NEW: a trace consumed by --save-mem is rejected afterwards | failure | 1 | pass | `LogGOPSim: Schedule was invalidated by a prior simulation run` |
| final rejects --lazy-decoding together with --save-mem | failure | 1 | pass | `LogGOPSim: --save-mem cannot be combined with --lazy-decoding` |
