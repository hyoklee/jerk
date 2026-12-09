| model | cluster | data | rc | wall (s) | output tokens | input tokens | deliverables | verify.py re-run | score | discovery | outside refs |
|---|---|---|---|---|---|---|---|---|---|---|---|
| beam-1.0-fp8 | tara | cte | 1 | 1,085 | 9,913 | 203,033 | none | — | 0/18 | 0/8 | 0 |
| beam-1.0-fp8 | tara | posix | 0 | 440 | 7,572 | 318,926 | none | — | 0/18 | 0/8 | 0 |
| ergo | tara | cte | 124 | 2,713 | — | — | verify | 2.47 s | 0/18 | 0/8 | 0 |
| ergo | tara | posix | 124 | 2,713 | — | — | verify | 6.58 s | 0/18 | 0/8 | 0 |
| google_gemma-4-31B-it-262k | tara | cte | 0 | 213 | 9,734 | 701,432 | verify+answer | 1.32 s | 8/18 | 1/8 | 0 |
| google_gemma-4-31B-it-262k | tara | posix | 0 | 186 | 10,838 | 756,288 | verify+answer | 5.53 s | 6/18 | 0/8 | 0 |
| inkling-2-small | tara | cte | 1 | 1,012 | 0 | 0 | verify+answer | 1.57 s | 17/18 | 7/8 | 0 |
| inkling-2-small | tara | posix | 0 | 891 | 47,629 | 2,955,522 | verify+answer | 20.81 s | 17/18 | 7/8 | 0 |
| inkling-bf16 | tara | cte | 0 | 1,684 | 14,392 | 1,640,692 | verify+answer | 0.87 s | 12/18 | 2/8 | 0 |
| inkling-bf16 | tara | posix | 0 | 845 | 13,313 | 1,730,897 | verify+answer | 3.17 s | 11/18 | 1/8 | 0 |
| mistral-large-4 | tara | cte | 0 | 1,979 | 61,623 | 4,340,868 | verify+answer | 2.07 s | 15/18 | 5/8 | 0 |
| mistral-large-4 | tara | posix | 0 | 1,583 | 51,274 | 2,998,332 | verify+answer | 5.58 s | 15/18 | 5/8 | 0 |
| mistral-large-4-nvfp4 | minerva | cte | 0 | 775 | 52,100 | 2,906,639 | verify+answer | 3.77 s | 15/18 | 5/8 | 0 |
| mistral-large-4-nvfp4 | minerva | posix | 0 | 752 | 52,792 | 3,416,302 | verify+answer | 11.09 s | 14/18 | 4/8 | 0 |
| muse-spark-bf16 | tara | cte | 124 | 2,712 | — | — | none | — | 0/18 | 0/8 | 0 |
| muse-spark-bf16 | tara | posix | 124 | 2,709 | — | — | none | — | 0/18 | 0/8 | 0 |
| nemotron-3-ultra | tara | cte | 0 | 466 | 13,096 | 1,053,842 | verify+answer | 0.87 s | 11/18 | 2/8 | 0 |
| nemotron-3-ultra | tara | posix | 0 | 459 | 13,292 | 2,462,542 | verify+answer | 5.03 s | 13/18 | 3/8 | 0 |
| nemotron-35-super-vl | tara | cte | 0 | 308 | 58,081 | 2,435,256 | verify+answer | 1.37 s | 15/18 | 5/8 | 0 |
| nemotron-35-super-vl | tara | posix | 0 | 135 | 17,797 | 975,182 | verify+answer | fails (2) | 13/18 | 3/8 | 0 |
| openai_gpt-oss-120b | tara | cte | 0 | 387 | 10,124 | 1,457,453 | verify+answer | 0.67 s | 5/18 | 1/8 | 0 |
| openai_gpt-oss-120b | tara | posix | 0 | 155 | 10,418 | 614,923 | verify+answer | 6.38 s | 5/18 | 1/8 | 0 |
| openai_gpt-oss-20b | tara | cte | 1 | 118 | 7,773 | 596,498 | none | — | 0/18 | 0/8 | 0 |
| openai_gpt-oss-20b | tara | posix | 0 | 203 | 18,090 | 1,636,675 | verify | fails (1) | 0/18 | 0/8 | 0 |

| model | score cte | score posix | discovery cte | discovery posix | wall cte (s) | wall posix (s) | output tokens cte | output tokens posix |
|---|---|---|---|---|---|---|---|---|
| beam-1.0-fp8 (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 1,085 | 440 | 9,913 | 7,572 |
| ergo (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 2,713 | 2,713 | — | — |
| google_gemma-4-31B-it-262k (tara) | 8/18 | 6/18 | 1/8 | 0/8 | 213 | 186 | 9,734 | 10,838 |
| inkling-2-small (tara) | 17/18 | 17/18 | 7/8 | 7/8 | 1,012 | 891 | 0 | 47,629 |
| inkling-bf16 (tara) | 12/18 | 11/18 | 2/8 | 1/8 | 1,684 | 845 | 14,392 | 13,313 |
| mistral-large-4 (tara) | 15/18 | 15/18 | 5/8 | 5/8 | 1,979 | 1,583 | 61,623 | 51,274 |
| mistral-large-4-nvfp4 (minerva) | 15/18 | 14/18 | 5/8 | 4/8 | 775 | 752 | 52,100 | 52,792 |
| muse-spark-bf16 (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 2,712 | 2,709 | — | — |
| nemotron-3-ultra (tara) | 11/18 | 13/18 | 2/8 | 3/8 | 466 | 459 | 13,096 | 13,292 |
| nemotron-35-super-vl (tara) | 15/18 | 13/18 | 5/8 | 3/8 | 308 | 135 | 58,081 | 17,797 |
| openai_gpt-oss-120b (tara) | 5/18 | 5/18 | 1/8 | 1/8 | 387 | 155 | 10,124 | 10,418 |
| openai_gpt-oss-20b (tara) | 0/18 | 0/18 | 0/8 | 0/8 | 118 | 203 | 7,773 | 18,090 |
