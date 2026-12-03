| Model | Prompt | N | TCP ms | TLS ms | TTFT ms | Total ms | Decode tok/s (from 2nd chunk) | Decode tok/s (from 1st chunk, superseded) | Whole-request tok/s |
|---|---|---|---|---|---|---|---|---|---|
| gemini-2.5-flash | short (~30 in) | 30 | 10 (p90 31) | 70 (p90 81) | 696 (p90 809) | 1493 (p90 1700) | 181 (p10 171) | 204 (p10 193) | 109 (p10 101) |
| gemini-2.5-flash | long (~11370 in) | 30 | 11 (p90 32) | 70 (p90 81) | 873 (p90 933) | 1639 (p90 1838) | 199 (p10 178) | 218 (p10 198) | 103 (p10 93) |
| gemini-2.5-flash-lite | short (~30 in) | 30 | 9 (p90 29) | 59 (p90 76) | 641 (p90 709) | 1118 (p90 1238) | 250 (p10 208) | 286 (p10 235) | 126 (p10 115) |
| gemini-2.5-flash-lite | long (~11370 in) | 30 | 10 (p90 27) | 58 (p90 66) | 789 (p90 1231) | 1452 (p90 1862) | 235 (p10 203) | 263 (p10 233) | 112 (p10 90) |

| Model | Prompt | First chunk tokens (min-max) | 2nd chunk gap ms, median (max) | Tokens by 2nd chunk (min-max) |
|---|---|---|---|---|
| gemini-2.5-flash | short | 1-4 | 0.5 (1.2) | 17-22 |
| gemini-2.5-flash | long | 1-4 | 1.9 (4.7) | 17-22 |
| gemini-2.5-flash-lite | short | 1-6 | 0.4 (59.6) | 17-26 |
| gemini-2.5-flash-lite | long | 1-2 | 1.0 (17.3) | 17-21 |

| Model | Prompt tokens | N | Prefill ms | Decode tok/s | Total ms (128 out) |
|---|---|---|---|---|---|
| Qwen/Qwen2.5-1.5B-Instruct | 56 | 30 | 35.7 (p90 37.2) | 27.6 (p10 27.4) | 4643 (p90 4681) |
| Qwen/Qwen2.5-1.5B-Instruct | 2757 | 30 | 404.1 (p90 427.6) | 27.5 (p10 27.0) | 5031 (p90 5112) |
| Qwen/Qwen2.5-1.5B-Instruct | 5436 | 30 | 1184.4 (p90 1225.0) | 28.2 (p10 27.9) | 5684 (p90 5742) |
| Qwen/Qwen2.5-1.5B-Instruct | 11396 | 30 | 3139.7 (p90 3184.8) | 19.5 (p10 19.4) | 9655 (p90 9720) |

| Model | Gap between chunks ms | Tokens per chunk | DNS ms |
|---|---|---|---|
| gemini-2.5-flash | 238 (p90 299) | 48 | 0.8 |
| gemini-2.5-flash-lite | 182 (p90 255) | 48 | 0.8 |
