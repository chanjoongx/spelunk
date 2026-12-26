# results (offline runs, muse-spark-1.3)

67 runs, model spend $2.57 (from the agent's own totals, all runs); tables below use the 65 runs whose root span arrived

| profile | runs | correct | answered | mean steps | mean tool calls | mean input tok | cached share | mean output tok | reasoning share of output | mean cost USD | median cost | max cost | mean wall s | p50 wall | max wall | tool time share | runs with a >20k-char tool result |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 17 | 17/17 | 17/17 | 5.8 | 6.2 | 114,515 | 56% | 2,030 | 70% | 0.0808 | 0.0499 | 0.3161 | 21.9 | 13.6 | 121.7 | 3.6% | 17 |
| v2 | 18 | 16/18 | 16/18 | 7.1 | 8.1 | 30,571 | 67% | 1,829 | 54% | 0.0235 | 0.0125 | 0.1096 | 20.3 | 12.9 | 65.2 | 2.9% | 0 |
| v3 | 12 | 9/12 | 9/12 | 8.6 | 10.5 | 28,669 | 51% | 1,989 | 47% | 0.0281 | 0.0154 | 0.0671 | 21.8 | 14.7 | 64.7 | 3.6% | 0 |
| v4 | 18 | 18/18 | 18/18 | 6.3 | 6.9 | 21,117 | 54% | 1,529 | 51% | 0.0204 | 0.0129 | 0.0524 | 17.2 | 14.4 | 37.3 | 3.2% | 0 |

## output cost share (all runs of a profile)

- v1: output (incl. reasoning) = 10.7% of cost; most expensive single model call = 58.7% of its run on average
- v2: output (incl. reasoning) = 33.1% of cost; most expensive single model call = 32.7% of its run on average
- v3: output (incl. reasoning) = 30.1% of cost; most expensive single model call = 30.0% of its run on average
- v4: output (incl. reasoning) = 31.8% of cost; most expensive single model call = 38.2% of its run on average

## per question mean cost USD / correct

| q | v1 | v2 | v3 | v4 |
|---|---|---|---|---|
| q1 | 0.0224 (3/3, 4.0 steps) | 0.0125 (3/3, 5.7 steps) | 0.0098 (2/2, 4.5 steps) | 0.0109 (3/3, 4.3 steps) |
| q2 | 0.0489 (3/3, 5.3 steps) | 0.0103 (3/3, 5.0 steps) | 0.0078 (2/2, 4.0 steps) | 0.0143 (3/3, 6.0 steps) |
| q3 | 0.0958 (3/3, 5.3 steps) | 0.0116 (3/3, 6.0 steps) | 0.0154 (2/2, 7.5 steps) | 0.0136 (3/3, 6.3 steps) |
| q4 | 0.2206 (3/3, 11.3 steps) | 0.0726 (1/3, 14.3 steps) | 0.0590 (1/2, 14.5 steps) | 0.0449 (3/3, 9.0 steps) |
| q5 | 0.0379 (3/3, 4.7 steps) | 0.0240 (3/3, 8.0 steps) | 0.0625 (0/2, 16.0 steps) | 0.0308 (3/3, 8.7 steps) |
| q6 | 0.0486 (2/2, 3.0 steps) | 0.0101 (3/3, 3.7 steps) | 0.0141 (2/2, 5.0 steps) | 0.0081 (3/3, 3.3 steps) |

## cache: cost of the first model call after a >20k-char tool result vs the calls after it (v1)

- q1 c437b218: 855/0/$0.0017  988/753/$0.0008  1674/881/$0.0016  *13474/753/$0.0169
- q2 9359e345: 865/0/$0.0015  1232/753/$0.0010  1974/1137/$0.0019  *12583/1905/$0.0140  *24382/12529/$0.0194
- q3 fd0642a5: 855/0/$0.0015  1039/753/$0.0010  *25158/0/$0.0320  26076/1009/$0.0326  *56455/25073/$0.0451
- q4 7e801419: 855/0/$0.0016  1678/0/$0.0027  *23982/1649/$0.0295  24470/23921/$0.0081  *63690/753/$0.0807  64165/24433/$0.0555  64281/63601/$0.0127  64657/64113/$0.0120  64968/64625/$0.0126
- q5 fa60d6de: 866/0/$0.0014  1235/753/$0.0010  2146/0/$0.0031  *17422/2033/$0.0218  17577/1137/$0.0209  18744/17393/$0.0078
- q6 cfb3ac7e: 853/0/$0.0015  1223/0/$0.0024  *34000/1137/$0.0434
- q1 6ce93aa6: 855/753/$0.0007  1224/753/$0.0015  1792/753/$0.0019  *13589/1777/$0.0167
- q2 77e7386b: 865/0/$0.0016  1231/753/$0.0011  1973/1137/$0.0019  *12579/753/$0.0152  *24377/12529/$0.0183  24521/1905/$0.0310
- q3 5856b0fb: 855/753/$0.0006  1225/0/$0.0018  1346/1137/$0.0009  2129/753/$0.0027  *34326/2033/$0.0417  34485/1265/$0.0442
- q4 e337a407: 855/753/$0.0009  1556/0/$0.0027  2878/753/$0.0035  *25181/2801/$0.0304  26424/25073/$0.0077  27097/26353/$0.0074  27272/26993/$0.0074  28478/27249/$0.0088  *56940/28401/$0.0436  59425/1521/$0.0787  59900/56817/$0.0164  61903/59889/$0.0147  62143/61809/$0.0126  62490/59377/$0.0167  68500/62449/$0.0266  *81002/62065/$0.0381
- q5 40a357b6: 866/0/$0.0014  966/753/$0.0007  1331/881/$0.0011  2265/1265/$0.0019  5410/2161/$0.0048  *20689/5361/$0.0228
- q1 72bb659a: 855/0/$0.0017  988/0/$0.0020  2676/753/$0.0029  *14475/881/$0.0188
- q2 5c1b92e7: 865/0/$0.0015  1237/0/$0.0023  2123/753/$0.0025  *12728/2033/$0.0140  *24531/12657/$0.0197
- q3 3576fed2: 855/0/$0.0015  1036/753/$0.0010  *25152/1009/$0.0308  25960/25073/$0.0054  *56335/25841/$0.0444
- q4 f3cf4ce6: 855/0/$0.0015  5131/753/$0.0063  *27437/5105/$0.0299  27913/369/$0.0360  29060/27889/$0.0072  29461/27377/$0.0083  *41736/29425/$0.0217  42337/41713/$0.0093  42514/42225/$0.0101
- q5 ebc42427: 866/0/$0.0016  *16142/0/$0.0233
- q6 554907af: 853/369/$0.0011  1223/0/$0.0026  *36049/753/$0.0462

## traces missing the root span

['692e3711', '0d58447d']

## trace ids

- v1 q1 c437b2180b28426d90588dc5fd9311c0 steps=4 cost=0.0210 ok=True answered=True
- v1 q2 9359e345da24409fa52b0b893b732cd5 steps=5 cost=0.0378 ok=True answered=True
- v1 q3 fd0642a5f3ad424aa635354392fb384c steps=5 cost=0.1122 ok=True answered=True
- v1 q4 7e8014192cf24443ac0841ddbb51eb2e steps=9 cost=0.2154 ok=True answered=True
- v1 q5 fa60d6dec4b844e0ac2cad776095be46 steps=6 cost=0.0560 ok=True answered=True
- v1 q6 cfb3ac7e6f2844e4885f5f6ea8347b69 steps=3 cost=0.0472 ok=True answered=True
- v1 q1 6ce93aa662ec4a9988d31af8bc9b6058 steps=4 cost=0.0208 ok=True answered=True
- v1 q2 77e7386b389c4ef6bb780ef583168801 steps=6 cost=0.0689 ok=True answered=True
- v1 q3 5856b0fbcfec44ac99d1a4f6d04ffb3f steps=6 cost=0.0919 ok=True answered=True
- v1 q4 e337a4077b9249bbbcd45024fd8a13e6 steps=16 cost=0.3161 ok=True answered=True
- v1 q5 40a357b6a99a40d0baaea8410c5e7cfe steps=6 cost=0.0328 ok=True answered=True
- v2 q1 1815dc52d27547ab87c07a2bf7ec8c27 steps=6 cost=0.0099 ok=True answered=True
- v2 q2 109603e96085474695d6b75a14e227b3 steps=5 cost=0.0103 ok=True answered=True
- v2 q3 0d0244143272467db211658f3edb1bc9 steps=6 cost=0.0151 ok=True answered=True
- v2 q4 a4808044bc5b4511b716f0854c4e172a steps=11 cost=0.0340 ok=True answered=True
- v2 q5 64956b9c7cff429a8affad45b1e0e508 steps=8 cost=0.0260 ok=True answered=True
- v2 q6 2ba4238838524851b4d6a8a763909b54 steps=4 cost=0.0121 ok=True answered=True
- v2 q1 6375e49851f3426d88f83833c44c9f8f steps=6 cost=0.0146 ok=True answered=True
- v2 q2 57896f41497c47aab2cffd6412513d1b steps=5 cost=0.0111 ok=True answered=True
- v2 q3 e8f4ce70f03d4b27878582a544ad8357 steps=7 cost=0.0114 ok=True answered=True
- v2 q4 ba65393a1a944516b7619219245b6fee steps=16 cost=0.1096 ok=False answered=False
- v2 q5 e719b6a588764674b2f41e68caf53fa6 steps=8 cost=0.0240 ok=True answered=True
- v2 q6 695e84b52b16478582d4392f5a388858 steps=3 cost=0.0074 ok=True answered=True
- v3 q1 f26681b67ab54e51aabf8afedcf1b3c6 steps=5 cost=0.0107 ok=True answered=True
- v3 q2 e00fff803e9944eb9023a27e6bfda1b1 steps=4 cost=0.0080 ok=True answered=True
- v3 q3 5ee7c6cc3b944d0a96c40fd5b5a35f88 steps=8 cost=0.0163 ok=True answered=True
- v3 q4 a37420a4b9544bdd98760ea76c885343 steps=13 cost=0.0512 ok=True answered=True
- v3 q5 40ab4c44afe741baa61aeef40e64feab steps=16 cost=0.0579 ok=False answered=False
- v3 q6 d08734d9dc44496e9a4b11350f8f6ce6 steps=4 cost=0.0091 ok=True answered=True
- v3 q1 a6ce2551e7a04d4890a62a3483e86201 steps=4 cost=0.0089 ok=True answered=True
- v3 q2 74b3875e95ec439e9395465ff9737f56 steps=4 cost=0.0076 ok=True answered=True
- v3 q3 e140e7ea204449199d69fbbb99c6b31e steps=7 cost=0.0146 ok=True answered=True
- v3 q4 f086dca7a1654829ae7d9c90e4d22eae steps=16 cost=0.0668 ok=False answered=False
- v3 q5 e9f16c87581d41899f660d3e0b157096 steps=16 cost=0.0671 ok=False answered=False
- v3 q6 faff8cc446bb4660a2c6815289a26478 steps=6 cost=0.0192 ok=True answered=True
- v4 q1 67e32ee445db4d35b295b2155a671242 steps=5 cost=0.0120 ok=True answered=True
- v4 q2 ec248cbb359f486c887113bc8a75719e steps=5 cost=0.0094 ok=True answered=True
- v4 q3 c790dd5a5af346cb9379df3df1a1f1b9 steps=8 cost=0.0166 ok=True answered=True
- v4 q4 057556e9840248cd9c0fdf96de71e3d6 steps=9 cost=0.0524 ok=True answered=True
- v4 q5 efed5859fb8b452ba5cbc7f39a2ba5aa steps=8 cost=0.0229 ok=True answered=True
- v4 q6 ab7144a7186446a589ff318133635f07 steps=4 cost=0.0102 ok=True answered=True
- v4 q1 d7273b893d3b4083ad0943f7d1b43176 steps=4 cost=0.0106 ok=True answered=True
- v4 q2 dee010fdb0fb4198979e6f9cbab12990 steps=9 cost=0.0267 ok=True answered=True
- v4 q3 2c5cbea72c9b439aaa03685654aff516 steps=6 cost=0.0138 ok=True answered=True
- v4 q4 d5b87ce2f57e4cdcae6d79f26be691c8 steps=9 cost=0.0419 ok=True answered=True
- v4 q5 54ca0a77eb0441db982433c2a0eb4a45 steps=9 cost=0.0331 ok=True answered=True
- v4 q6 262c8ec284c24682b7793f25f76079c3 steps=3 cost=0.0082 ok=True answered=True
- v4 q1 9645ed535efa405f903eb45114fffba0 steps=4 cost=0.0100 ok=True answered=True
- v4 q2 d4a2c29a4f4e446fbcf337740e875ce6 steps=4 cost=0.0069 ok=True answered=True
- v4 q3 5b35867af4cb4c8796dcd82753775b43 steps=5 cost=0.0103 ok=True answered=True
- v4 q4 0575bb8794df4d77b127f23bdf4b568a steps=9 cost=0.0403 ok=True answered=True
- v4 q5 30d314c344954ee7aff6e9bb938d757d steps=9 cost=0.0363 ok=True answered=True
- v4 q6 a979b7df066c492097913b5c95e1fde8 steps=3 cost=0.0060 ok=True answered=True
- v1 q1 72bb659a6d5f4227afca646351089d77 steps=4 cost=0.0254 ok=True answered=True
- v1 q2 5c1b92e7597a422cb5e1b7f80e6b7bdb steps=5 cost=0.0401 ok=True answered=True
- v1 q3 3576fed25ac343269d028901711c3e85 steps=5 cost=0.0831 ok=True answered=True
- v1 q4 f3cf4ce646a84899851616578a5617a3 steps=9 cost=0.1303 ok=True answered=True
- v1 q5 ebc424275ae44a1d87fe4606000de3b5 steps=2 cost=0.0249 ok=True answered=True
- v1 q6 554907af6b0a41feaba758fffb584c01 steps=3 cost=0.0499 ok=True answered=True
- v2 q1 f0f3d2a690d3456589d068cd5488080a steps=5 cost=0.0130 ok=True answered=True
- v2 q2 7a2eff099e0849e9b9cc66da64445a52 steps=5 cost=0.0096 ok=True answered=True
- v2 q3 80c5492a51b54aaaa9fc1185b75a816f steps=5 cost=0.0083 ok=True answered=True
- v2 q4 363921d6ff4e4e889eaea1f692a174a6 steps=16 cost=0.0740 ok=False answered=False
- v2 q5 ea447d302f5142e0bfe905b19a289821 steps=8 cost=0.0218 ok=True answered=True
- v2 q6 acf96ab5ae6f40de8d0439df57110c16 steps=4 cost=0.0108 ok=True answered=True

## the call after the tool budget (step 9 and later)

| profile | runs that reached it | calls | input tok | cached tok | cached share | mean cost of the call |
|---|---|---|---|---|---|---|
| v4 | 6/18 | 6 | 40,321 | 113 | 0.3% | $0.0125 |
