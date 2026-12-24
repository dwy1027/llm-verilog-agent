# Model comparison

Mock rows are pipeline plumbing checks, not model repair scores.

| Run | Model | Dataset | Repairs | pass@1 | Repair success | Synth pass | Avg tokens | Avg latency s | Plumbing only |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| qwen15b_builtin_diff | local-model | builtin | 0 | 0.3750 (3/8) | n/a | 0.8750 | 433.2 | 5.635 | no |
| qwen15b_builtin_diff | local-model | builtin | 2 | 0.3750 (3/8) | 0.0000 | 0.8750 | 2146.2 | 15.917 | no |
| qwen15b_builtin_nodiff | local-model | builtin | 0 | 0.3750 (3/8) | n/a | 0.8750 | 433.2 | 5.704 | no |
| qwen15b_builtin_nodiff | local-model | builtin | 2 | 0.3750 (3/8) | 0.0000 | 0.8750 | 2242.4 | 18.560 | no |
| qwen15b_verilogeval64_diff | local-model | verilogeval | 0 | 0.2656 (17/64) | n/a | 0.8906 | 439.0 | 6.370 | no |
| qwen15b_verilogeval64_diff | local-model | verilogeval | 2 | 0.2656 (17/64) | 0.0000 | 0.8906 | 2153.4 | 16.057 | no |
| qwen3b_builtin_diff | local-model | builtin | 0 | 0.1250 (1/8) | n/a | 0.6250 | 420.6 | 10.481 | no |
| qwen3b_builtin_diff | local-model | builtin | 2 | 0.3750 (3/8) | 0.0000 | 0.7500 | 1682.8 | 24.121 | no |
| qwen3b_verilogeval32_diff | local-model | verilogeval | 0 | 0.2500 (8/32) | n/a | 0.6562 | 351.7 | 6.141 | no |
| qwen3b_verilogeval32_diff | local-model | verilogeval | 2 | 0.4062 (13/32) | 0.1739 | 0.8125 | 1584.8 | 16.665 | no |
