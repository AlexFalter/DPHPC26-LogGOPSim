# Operations taken from the event queue

Builds: base 76451de, final-nogroup 52351b2, final 52351b2

| set | trace | parameters | build | taken | put back | longest queue | finishing times |
|---|---|---|---|---|---|---|---|
| retry | ring-p8-16k | default | base | 351,735,865 | 351,391,801 | 131,072 | same |
| retry | ring-p8-16k | default | final | 456,050 | 111,986 | 131,072 | same |
| retry | ring-p8-16k | default | final-nogroup | 351,735,865 | 351,391,801 | 131,072 | same |
| retry | ring-p8-16k | -o 0 -g 5 | base | 134,553,600 | 134,209,536 | 131,072 | same |
| retry | ring-p8-16k | -o 0 -g 5 | final | 360,447 | 16,383 | 131,072 | same |
| retry | ring-p8-16k | -o 0 -g 5 | final-nogroup | 134,553,600 | 134,209,536 | 131,072 | same |
| retry | pipelinedringdep-4cpu | -g 0 -o 3 | base | 33,962,979 | 33,618,915 | 32,774 | same |
| retry | pipelinedringdep-4cpu | -g 0 -o 3 | final | 433,119 | 89,055 | 32,774 | same |
| retry | pipelinedringdep-4cpu | -g 0 -o 3 | final-nogroup | 33,962,979 | 33,618,915 | 32,774 | same |
| retry | pipelinedringdep-4cpu-4nic | -g 0 -o 3 | base | 33,962,979 | 33,618,915 | 32,774 | same |
| retry | pipelinedringdep-4cpu-4nic | -g 0 -o 3 | final | 449,495 | 105,431 | 32,774 | same |
| retry | pipelinedringdep-4cpu-4nic | -g 0 -o 3 | final-nogroup | 33,962,979 | 33,618,915 | 32,774 | same |
| retry | alltoall-p256 | -o 0 -g 5 | base | 8,486,400 | 8,290,560 | 130,560 | same |
| retry | alltoall-p256 | -o 0 -g 5 | final | 260,864 | 65,024 | 130,560 | same |
| retry | alltoall-p256 | -o 0 -g 5 | final-nogroup | 8,486,400 | 8,290,560 | 130,560 | same |
| retry | alltoall-p256 | default | base | 25,002,240 | 24,806,400 | 130,560 | same |
| retry | alltoall-p256 | default | final | 390,656 | 194,816 | 130,560 | same |
| retry | alltoall-p256 | default | final-nogroup | 25,002,240 | 24,806,400 | 130,560 | same |
| default | stencil3d-p64-n1e6-inferred | default | base | 3,769,472 | 2,307,840 | 768 | same |
| default | stencil3d-p64-n1e6-inferred | default | final | 2,230,912 | 769,280 | 768 | same |
| default | stencil3d-p64-n1e6-inferred | default | final-nogroup | 3,769,472 | 2,307,840 | 768 | same |
| default | stencil3d-p64-n1e7-inferred | default | base | 37,691,584 | 23,076,480 | 768 | same |
| default | stencil3d-p64-n1e7-inferred | default | final | 22,307,264 | 7,692,160 | 768 | same |
| default | stencil3d-p64-n1e7-inferred | default | final-nogroup | 37,691,584 | 23,076,480 | 768 | same |
| default | stencil3d-p32768-n1e7-inferred | default | base | 36,929,536 | 22,609,920 | 393,216 | same |
| default | stencil3d-p32768-n1e7-inferred | default | final | 21,856,256 | 7,536,640 | 393,216 | same |
| default | stencil3d-p32768-n1e7-inferred | default | final-nogroup | 36,929,536 | 22,609,920 | 393,216 | same |
| default | stencil3d-p64-n1e6-custom | default | base | 3,769,472 | 2,307,840 | 768 | same |
| default | stencil3d-p64-n1e6-custom | default | final | 2,230,912 | 769,280 | 768 | same |
| default | stencil3d-p64-n1e6-custom | default | final-nogroup | 3,769,472 | 2,307,840 | 768 | same |
| default | stencil3d-p64-n1e6-wide | default | base | 1,688,580 | 226,948 | 768 | same |
| default | stencil3d-p64-n1e6-wide | default | final | 1,688,579 | 226,947 | 768 | same |
| default | stencil3d-p64-n1e6-wide | default | final-nogroup | 1,688,580 | 226,948 | 768 | same |
| default | alltoall-p64-n1e6-inferred | default | base | 32,243,712 | 30,748,032 | 8,064 | same |
| default | alltoall-p64-n1e6-inferred | default | final | 2,471,808 | 976,128 | 8,064 | same |
| default | alltoall-p64-n1e6-inferred | default | final-nogroup | 32,243,712 | 30,748,032 | 8,064 | same |
| default | dp_nccl-p64-n1e7-inferred | default | base | 70,268,096 | 56,303,488 | 704 | same |
| default | dp_nccl-p64-n1e7-inferred | default | final | 25,996,736 | 12,032,128 | 576 | same |
| default | dp_nccl-p64-n1e7-inferred | default | final-nogroup | 70,268,096 | 56,303,488 | 704 | same |
| default | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | default | base | 2,851,022 | 2,828,130 | 8,192 | same |
| default | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | default | final | 61,625 | 38,733 | 8,192 | same |
| default | atlahs_dlrm_4_rt-p4-n1.6676e4-inferred | default | final-nogroup | 2,851,022 | 2,828,130 | 8,192 | same |
| default | atlahs_cloverleaf_8-p8-n1.32846e5-inferred | default | base | 200,811 | 38,334 | 32 | same |
| default | atlahs_cloverleaf_8-p8-n1.32846e5-inferred | default | final | 194,080 | 31,603 | 32 | same |
| default | atlahs_cloverleaf_8-p8-n1.32846e5-inferred | default | final-nogroup | 200,811 | 38,334 | 32 | same |
| default | atlahs_lammps_64-p64-n1.01853e6-inferred | default | base | 1,319,074 | 112,338 | 610 | same |
| default | atlahs_lammps_64-p64-n1.01853e6-inferred | default | final | 1,295,663 | 88,927 | 448 | same |
| default | atlahs_lammps_64-p64-n1.01853e6-inferred | default | final-nogroup | 1,319,074 | 112,338 | 610 | same |
| default | atlahs_openmx_32-p32-n1.38822e6-inferred | default | base | 2,207,266 | 424,712 | 253 | same |
| default | atlahs_openmx_32-p32-n1.38822e6-inferred | default | final | 2,078,129 | 295,575 | 192 | same |
| default | atlahs_openmx_32-p32-n1.38822e6-inferred | default | final-nogroup | 2,207,266 | 424,712 | 253 | same |
| default | atlahs_icon_64-p64-n3.09815e6-inferred | default | base | 4,854,137 | 1,032,757 | 350 | same |
| default | atlahs_icon_64-p64-n3.09815e6-inferred | default | final | 4,628,763 | 807,383 | 349 | same |
| default | atlahs_icon_64-p64-n3.09815e6-inferred | default | final-nogroup | 4,854,137 | 1,032,757 | 350 | same |
| default | atlahs_lulesh_27-p27-n3.88218e6-inferred | default | base | 5,921,122 | 1,370,550 | 104 | same |
| default | atlahs_lulesh_27-p27-n3.88218e6-inferred | default | final | 5,504,230 | 953,658 | 102 | same |
| default | atlahs_lulesh_27-p27-n3.88218e6-inferred | default | final-nogroup | 5,921,122 | 1,370,550 | 104 | same |
| default | atlahs_grok_32-p32-n4.0616e6-inferred | default | base | 28,176,787 | 23,450,739 | 17,496 | same |
| default | atlahs_grok_32-p32-n4.0616e6-inferred | default | final | 14,134,241 | 9,408,193 | 17,496 | same |
| default | atlahs_grok_32-p32-n4.0616e6-inferred | default | final-nogroup | 28,176,787 | 23,450,739 | 17,496 | same |
| default | atlahs_hpcg_32-p32-n4.09482e6-inferred | default | base | 6,103,544 | 1,272,984 | 192 | same |
| default | atlahs_hpcg_32-p32-n4.09482e6-inferred | default | final | 5,655,609 | 825,049 | 192 | same |
| default | atlahs_hpcg_32-p32-n4.09482e6-inferred | default | final-nogroup | 6,103,544 | 1,272,984 | 192 | same |
| default | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | default | base | 21,463,439 | 15,693,469 | 2,432 | same |
| default | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | default | final | 8,517,489 | 2,747,519 | 2,432 | same |
| default | atlahs_llama7b_16_rt-p4-n5.32423e6-inferred | default | final-nogroup | 21,463,439 | 15,693,469 | 2,432 | same |
| default | atlahs_milc_32-p32-n1.05539e7-inferred | default | base | 14,350,049 | 2,272,016 | 192 | same |
| default | atlahs_milc_32-p32-n1.05539e7-inferred | default | final | 13,956,104 | 1,878,071 | 192 | same |
| default | atlahs_milc_32-p32-n1.05539e7-inferred | default | final-nogroup | 14,350,049 | 2,272,016 | 192 | same |
| default | atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | default | base | 3,568,964,568 | 3,556,464,098 | 148,423 | same |
| default | atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | default | final | 20,777,432 | 8,276,962 | 40,365 | same |
| default | atlahs_moe8x8b_64_rt-p16-n1.14817e7-inferred | default | final-nogroup | 3,568,964,568 | 3,556,464,098 | 148,423 | same |

Counted a second way: 0 rows, 0 agree.
