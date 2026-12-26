# results (sentry runs, muse-spark-1.3)

78 runs, model spend $1.93 (from the agent's own totals, all runs); tables below use the 78 runs whose root span arrived

| profile | runs | correct | answered | mean steps | mean tool calls | mean input tok | cached share | mean output tok | reasoning share of output | mean cost USD | median cost | max cost | mean wall s | p50 wall | max wall | tool time share | runs with a >20k-char tool result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 12 | 12/12 | 12/12 | 4.8 | 4.9 | 67,100 | 35% | 1,241 | 60% | 0.0631 | 0.0514 | 0.1241 | 12.9 | 11.9 | 24.9 | 2.4% | 12 |
| v4 | 36 | 35/36 | 36/36 | 6.1 | 7.0 | 17,818 | 53% | 1,420 | 47% | 0.0178 | 0.0138 | 0.0437 | 13.0 | 11.5 | 29.9 | 2.2% | 0 |
| v5 | 30 | 30/30 | 30/30 | 6.0 | 6.8 | 19,315 | 60% | 1,526 | 52% | 0.0178 | 0.0132 | 0.0443 | 13.9 | 10.3 | 36.5 | 2.0% | 0 |

## output cost share (all runs of a profile)

- v1: output (incl. reasoning) = 8.4% of cost; most expensive single model call = 65.5% of its run on average
- v4: output (incl. reasoning) = 33.8% of cost; most expensive single model call = 38.9% of its run on average
- v5: output (incl. reasoning) = 36.5% of cost; most expensive single model call = 35.1% of its run on average

## per question mean cost USD / correct

| q | v1 | v4 | v5 |
|---|---|---|---|
| q1 | 0.0277 (2/2, 3.5 steps) | 0.0092 (6/6, 4.3 steps) | 0.0120 (5/5, 5.2 steps) |
| q2 | 0.0605 (2/2, 6.0 steps) | 0.0133 (6/6, 5.5 steps) | 0.0125 (5/5, 5.2 steps) |
| q3 | 0.1019 (2/2, 5.5 steps) | 0.0141 (6/6, 6.3 steps) | 0.0109 (5/5, 5.2 steps) |
| q4 | 0.0823 (2/2, 5.0 steps) | 0.0312 (6/6, 7.8 steps) | 0.0367 (5/5, 8.6 steps) |
| q5 | 0.0349 (2/2, 5.5 steps) | 0.0300 (5/6, 9.0 steps) | 0.0248 (5/5, 8.0 steps) |
| q6 | 0.0713 (2/2, 3.5 steps) | 0.0092 (6/6, 3.3 steps) | 0.0099 (5/5, 3.6 steps) |

## cache: cost of the first model call after a >20k-char tool result vs the calls after it (v1)

- q1 76d3f922: 855/0/$0.0016  1250/753/$0.0015  *23829/1137/$0.0304
- q2 c25f733a: 865/0/$0.0015  1232/753/$0.0011  1974/0/$0.0031  *13077/1905/$0.0148  *24884/1137/$0.0326
- q3 7bbe551f: 855/753/$0.0007  1035/753/$0.0010  *25149/0/$0.0319  26052/25073/$0.0056  *56428/25969/$0.0444
- q4 1288905c: 855/0/$0.0016  1680/753/$0.0019  *23983/0/$0.0311  25312/23921/$0.0091  *41506/25201/$0.0281  41684/1649/$0.0525
- q5 acd59ec9: 866/0/$0.0014  1235/753/$0.0010  2146/753/$0.0024  4098/1137/$0.0043  *19372/4081/$0.0215  19499/19313/$0.0033  20666/19441/$0.0075
- q6 3670641a: 853/753/$0.0007  1225/0/$0.0024  *34004/753/$0.0435  36081/1137/$0.0464
- q1 3b88df77: 855/0/$0.0018  993/753/$0.0010  1266/881/$0.0013  *13329/369/$0.0180
- q2 fbea6a31: 865/0/$0.0016  1043/369/$0.0013  1411/1009/$0.0010  1934/1393/$0.0013  2077/1905/$0.0009  *24328/2033/$0.0294  24493/753/$0.0324
- q3 251644d6: 855/753/$0.0007  1034/369/$0.0014  *25153/1009/$0.0308  26063/25073/$0.0059  *56445/753/$0.0708  56662/56433/$0.0107
- q4 e0f4ae0d: 855/0/$0.0017  2703/753/$0.0030  *25005/2673/$0.0293  25490/24945/$0.0065
- q5 f6f26289: 866/0/$0.0014  1232/369/$0.0014  2143/753/$0.0022  *17416/1137/$0.0235
- q6 d934bffb: 853/0/$0.0015  1225/753/$0.0018  *36051/753/$0.0465

## traces missing the root span

[]

## trace ids

- v1 q1 76d3f922172e41b2ba51825329d47c5b steps=3 cost=0.0335 ok=True answered=True
- v1 q2 c25f733a2b36463394c0b2c0a36499ea steps=5 cost=0.0530 ok=True answered=True
- v1 q3 7bbe551fe7e84c6ca59b51d0d3a2be9c steps=5 cost=0.0835 ok=True answered=True
- v1 q4 1288905c68fb4c82a0f152c89f5dc3ae steps=6 cost=0.1241 ok=True answered=True
- v1 q5 acd59ec923a94c87a753a919640f5b19 steps=7 cost=0.0413 ok=True answered=True
- v1 q6 3670641a34b742b1b5fc164cde09e553 steps=4 cost=0.0929 ok=True answered=True
- v4 q1 ab99080083db46269f08549fe777cf94 steps=4 cost=0.0110 ok=True answered=True
- v4 q2 27f000d7bc0c430caf5b122401248583 steps=7 cost=0.0199 ok=True answered=True
- v4 q3 de04360ab05740c3b72d522f197423cd steps=5 cost=0.0109 ok=True answered=True
- v4 q4 15b168c59b194bf4a62855ec6b22db4a steps=5 cost=0.0140 ok=True answered=True
- v4 q5 7d3486141d6a4b7bbf768cf66527f109 steps=9 cost=0.0283 ok=True answered=True
- v4 q6 43491c2af2c44754ac57cdffe85b532f steps=3 cost=0.0096 ok=True answered=True
- v1 q1 3b88df7750aa4cbda6c1795c2d211b5b steps=4 cost=0.0220 ok=True answered=True
- v1 q2 fbea6a318f9648998bde9b98a78d41a5 steps=7 cost=0.0679 ok=True answered=True
- v1 q3 251644d6fb4f43f39d0bd43068dfbbd8 steps=6 cost=0.1203 ok=True answered=True
- v1 q4 e0f4ae0d64e74fc6bbc5d0f4d86893d1 steps=4 cost=0.0405 ok=True answered=True
- v1 q5 f6f26289c1674ff0b5d6622f8de58dd5 steps=4 cost=0.0285 ok=True answered=True
- v1 q6 d934bffb86244ae89d9fb7a1478c508b steps=3 cost=0.0497 ok=True answered=True
- v4 q1 16307b67c2ef4b04bd457220f48e8038 steps=4 cost=0.0084 ok=True answered=True
- v4 q2 916d988dfa59412fa346abcd9742f0d3 steps=5 cost=0.0091 ok=True answered=True
- v4 q3 57c987defd5147239c6bb2ca44aefec3 steps=7 cost=0.0148 ok=True answered=True
- v4 q4 e14331dfb5c74d9689b949c5f6aeaec6 steps=9 cost=0.0358 ok=True answered=True
- v4 q5 637912ba94c0459fbd4cf80cecb5d320 steps=9 cost=0.0270 ok=False answered=True
- v4 q6 7d3d29a4c0144d5aa97244fb0503e6fb steps=3 cost=0.0064 ok=True answered=True
- v4 q1 8ebd4d39d7ef4726a2f20e0cbcdacb52 steps=5 cost=0.0112 ok=True answered=True
- v4 q2 c8c17d5706e94e53a9558117c1b209c3 steps=5 cost=0.0121 ok=True answered=True
- v4 q3 557d95d2306c46f49e48f93089ddecc6 steps=6 cost=0.0138 ok=True answered=True
- v4 q4 63e957dd018d445c89097cc31e28ff89 steps=9 cost=0.0296 ok=True answered=True
- v4 q5 58f91af2da304c719d573d13f5155f57 steps=9 cost=0.0293 ok=True answered=True
- v4 q6 170e3001bbdf431b96380f9deba2db20 steps=3 cost=0.0059 ok=True answered=True
- v4 q1 3e1cf11e22be4ae098fcc247d8003b42 steps=4 cost=0.0073 ok=True answered=True
- v4 q2 d5c87a94ae7a4b08b2c241ae463dfcf1 steps=7 cost=0.0214 ok=True answered=True
- v4 q3 b7282e6e6ad24d10aa4f0d4cf7563606 steps=4 cost=0.0116 ok=True answered=True
- v4 q4 9b0dde95378745deb7a3e75565532f77 steps=9 cost=0.0437 ok=True answered=True
- v4 q5 826a4b6280e04dbfa01837eac2faab08 steps=9 cost=0.0319 ok=True answered=True
- v4 q6 dda8727ae73743f69171d3bde73db4c3 steps=4 cost=0.0137 ok=True answered=True
- v4 q1 0e4db5a2230845a5a9708dbe373c3afa steps=5 cost=0.0099 ok=True answered=True
- v4 q2 e52176a3f251463f8c760080d993f2ec steps=4 cost=0.0071 ok=True answered=True
- v4 q3 3dfd182071404721ac8e2f8e1518d70e steps=8 cost=0.0165 ok=True answered=True
- v4 q4 76e24f92570e46a3b081c9beb0ca7eae steps=9 cost=0.0413 ok=True answered=True
- v4 q5 9e03f0c599d046c394b6d9c3136bf100 steps=9 cost=0.0338 ok=True answered=True
- v4 q6 0db24d76818b46d392f8fb8750e81fd4 steps=4 cost=0.0117 ok=True answered=True
- v4 q1 de255a52cc834f20b7064189908bd945 steps=4 cost=0.0071 ok=True answered=True
- v4 q2 3c336933eeb4403a868c37a6b91f6ef2 steps=5 cost=0.0103 ok=True answered=True
- v4 q3 8a8af88ecf504b1fb43785c3b22bb868 steps=8 cost=0.0173 ok=True answered=True
- v4 q4 bad45da8564c45a9aa17b2a9e0ab1451 steps=6 cost=0.0228 ok=True answered=True
- v4 q5 c2a8569c44cc4702ac9025c50a7de01d steps=9 cost=0.0296 ok=True answered=True
- v4 q6 d84ae5dde288497cb091120cfb5da554 steps=3 cost=0.0079 ok=True answered=True
- v5 q1 0dd44f9ae0d3423e9667c1c6e073886a steps=4 cost=0.0113 ok=True answered=True
- v5 q2 0a2c296d25c043b3b64a4b5edcdaa6c8 steps=5 cost=0.0151 ok=True answered=True
- v5 q3 bb50c2d7cd0446fe9d8e6162f4a3df4e steps=7 cost=0.0134 ok=True answered=True
- v5 q4 fb18921bdad24f03ab3783d8ae844606 steps=9 cost=0.0443 ok=True answered=True
- v5 q5 e8c2b0b0570d42eba69bd15b0c9a85b1 steps=6 cost=0.0142 ok=True answered=True
- v5 q6 ad755ae16fe54d3f9f95494809812192 steps=3 cost=0.0075 ok=True answered=True
- v5 q1 efbebb74b4224bdbb56fa214ff9e54db steps=6 cost=0.0129 ok=True answered=True
- v5 q2 63309a516a644726bf4d08bf76b3e041 steps=8 cost=0.0222 ok=True answered=True
- v5 q3 a093cfdf717143eeaeba3e3cf229db69 steps=5 cost=0.0130 ok=True answered=True
- v5 q4 e826f7a20e8c4095a0aec3fcdd83cdaa steps=9 cost=0.0393 ok=True answered=True
- v5 q5 8dbfbf502a5b4b23b5f0bb072ddd1466 steps=9 cost=0.0284 ok=True answered=True
- v5 q6 3146e3a09bd34e50840d21a99ebb642d steps=4 cost=0.0110 ok=True answered=True
- v5 q1 667ca5846c854bb9b0e8b22bab5ce3e5 steps=5 cost=0.0109 ok=True answered=True
- v5 q2 825f6fe945db4c4b84dae7828621693d steps=4 cost=0.0087 ok=True answered=True
- v5 q3 7b956a592a0d46f78811f94281941e25 steps=4 cost=0.0097 ok=True answered=True
- v5 q4 88248fe6a43c498e81af5c9a609984ed steps=7 cost=0.0284 ok=True answered=True
- v5 q5 08d5062c9bc5456d8ddb67c7fa6745d9 steps=7 cost=0.0222 ok=True answered=True
- v5 q6 eff8547c4ea748d39c059544f2fa5084 steps=3 cost=0.0063 ok=True answered=True
- v5 q1 0d0771ee402e428cae83c8e557f73674 steps=6 cost=0.0112 ok=True answered=True
- v5 q2 6775966e7afa4ed6991a77e791701a66 steps=4 cost=0.0081 ok=True answered=True
- v5 q3 f54ae0af98b4449cb94f44f1cd6cd27d steps=4 cost=0.0068 ok=True answered=True
- v5 q4 c87b4d2edd314addb138b176fbeced8d steps=9 cost=0.0353 ok=True answered=True
- v5 q5 d5d64bc8744f49b8ab9548e9c4bd2f75 steps=9 cost=0.0246 ok=True answered=True
- v5 q6 783e00399b9f4a6288e13d3791d626d3 steps=4 cost=0.0143 ok=True answered=True
- v5 q1 15d8c299b49940a3b64ccf483695b918 steps=5 cost=0.0136 ok=True answered=True
- v5 q2 0c78c156126b4375a90b7a1360c57205 steps=5 cost=0.0082 ok=True answered=True
- v5 q3 be9d9d6a6d53426886636b007c09c466 steps=6 cost=0.0116 ok=True answered=True
- v5 q4 a3b960879fae4ba7b19282376cb73aa4 steps=9 cost=0.0362 ok=True answered=True
- v5 q5 cc80a118a2ec4030b4898813bc7c5634 steps=9 cost=0.0346 ok=True answered=True
- v5 q6 f3d2333a6b74408c8d67508b5a24be82 steps=4 cost=0.0103 ok=True answered=True

## the call after the tool budget (step 9 and later)

| profile | runs that reached it | calls | input tok | cached tok | cached share | mean cost of the call |
|---|---|---|---|---|---|---|
| v4 | 10/36 | 10 | 62,859 | 791 | 1.3% | $0.0117 |
| v5 | 7/30 | 7 | 54,494 | 38,822 | 71.2% | $0.0081 |
