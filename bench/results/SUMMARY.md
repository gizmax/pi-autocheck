### Model A (35B MoE, vLLM)

| Tasks | Mode | Variant | Passed | Turns | Turns vs base (95 % CI) | Output tokens | Wall time | Wall vs base (95 % CI) |
|---|---|---|---|---|---|---|---|---|
| short | ticket | base | 26/26 | 7.2 | – | 2615 | 47 s | – |
| short | ticket | pack | 26/26 | 6.5 | -10 % (-41 to +31) | 2964 | 50 s | +6 % (-37 to +58) |
| short | ticket | **autocheck** | 26/26 | 4.5 | -37 % (-58 to -15) | 2382 | 40 s | -14 % (-43 to +14) |
| short | ticket | terminal | 26/26 | 6.7 | -7 % (-33 to +23) | 4072 | 67 s | +44 % (-20 to +121) |
| short | ticket | hmm | 26/26 | 4.1 | -43 % (-56 to -27) | 3099 | 50 s | +6 % (-16 to +35) |
| short | free | base | 26/26 | 7.3 | – | 2462 | 41 s | – |
| short | free | pack | 26/26 | 8.2 | +13 % (-26 to +60) | 3628 | 62 s | +50 % (-25 to +156) |
| short | free | **autocheck** | 26/26 | 4.3 | -41 % (-56 to -22) | 1999 | 33 s | -20 % (-36 to -2) |
| short | free | terminal | 26/26 | 7.5 | +3 % (-18 to +28) | 4236 | 71 s | +71 % (-12 to +197) |
| short | free | hmm | 26/26 | 4.7 | -35 % (-51 to -17) | 3128 | 51 s | +23 % (-5 to +52) |
| long | ticket | base | 7/8 | 40.2 | – | 37432 | 650 s | – |
| long | ticket | **autocheck** | 8/8 | 18.8 | -53 % (-59 to -47) | 31500 | 561 s | -14 % (-40 to +6) |
| long | ticket | terminal | 7/8 | 27.4 | -32 % (-50 to -20) | 42893 | 741 s | +14 % (+2 to +30) |
| long | ticket | hmm | 5/8 | 8.0 | -80 % (-93 to -54) | 35380 | 586 s | -10 % (-39 to +42) |
| long | free | base | 6/8 | 30.6 | – | 27168 | 464 s | – |
| long | free | **autocheck** | 8/8 | 17.8 | -42 % (-58 to -24) | 33643 | 596 s | +28 % (-5 to +51) |
| long | free | terminal | 5/8 | 11.6 | -62 % (-85 to -41) | 32315 | 545 s | +17 % (-8 to +43) |
| long | free | hmm | 4/8 | 13.8 | -55 % (-91 to -15) | 41973 | 730 s | +57 % (-9 to +101) |

334 runs recorded, 10 of them hit a server outage and are excluded.

### Model B (35B MoE, MLX)

| Tasks | Mode | Variant | Passed | Turns | Turns vs base (95 % CI) | Output tokens | Wall time | Wall vs base (95 % CI) |
|---|---|---|---|---|---|---|---|---|
| short | ticket | base | 39/39 | 4.7 | – | 1256 | 12 s | – |
| short | ticket | pack | 39/39 | 3.4 | -29 % (-37 to -21) | 1535 | 14 s | +20 % (-14 to +78) |
| short | ticket | **autocheck** | 39/39 | 2.8 | -42 % (-51 to -28) | 1501 | 14 s | +22 % (-3 to +47) |
| short | ticket | terminal | 39/39 | 2.5 | -46 % (-52 to -40) | 1386 | 12 s | +5 % (-14 to +26) |
| short | ticket | hmm | 39/39 | 2.3 | -51 % (-57 to -45) | 2029 | 17 s | +46 % (+25 to +74) |
| short | free | base | 39/39 | 5.6 | – | 1445 | 14 s | – |
| short | free | pack | 39/39 | 4.0 | -28 % (-38 to -16) | 1613 | 15 s | +8 % (-12 to +37) |
| short | free | **autocheck** | 39/39 | 2.6 | -53 % (-62 to -40) | 1313 | 12 s | -9 % (-30 to +23) |
| short | free | terminal | 39/39 | 2.8 | -49 % (-57 to -43) | 1565 | 14 s | +0 % (-16 to +21) |
| short | free | hmm | 39/39 | 2.4 | -58 % (-63 to -52) | 2056 | 17 s | +23 % (+10 to +38) |
| long | ticket | base | 12/12 | 11.4 | – | 15666 | 126 s | – |
| long | ticket | pack | 12/12 | 8.7 | -24 % (-42 to -5) | 19064 | 151 s | +20 % (+8 to +32) |
| long | ticket | **autocheck** | 12/12 | 3.3 | -71 % (-75 to -65) | 17018 | 133 s | +5 % (-6 to +15) |
| long | ticket | terminal | 11/12 | 5.2 | -54 % (-60 to -48) | 22619 | 176 s | +40 % (+13 to +64) |
| long | ticket | hmm | 12/12 | 3.5 | -69 % (-79 to -61) | 20542 | 155 s | +23 % (+9 to +35) |
| long | free | base | 12/12 | 11.8 | – | 16945 | 139 s | – |
| long | free | pack | 11/12 | 6.2 | -47 % (-56 to -32) | 23515 | 185 s | +33 % (+8 to +92) |
| long | free | **autocheck** | 12/12 | 3.8 | -68 % (-72 to -59) | 18462 | 145 s | +4 % (-9 to +24) |
| long | free | terminal | 12/12 | 6.4 | -46 % (-49 to -42) | 21662 | 170 s | +22 % (-9 to +57) |
| long | free | hmm | 11/12 | 3.8 | -68 % (-78 to -53) | 28425 | 214 s | +54 % (+32 to +99) |

528 runs recorded, 18 of them hit a server outage and are excluded.

### autocheck against hmm, directly

| Model | Tasks | Mode | Turns | Output tokens | Wall time |
|---|---|---|---|---|---|
| A | short | ticket | +9 % (-18 to +42) | -23 % (-50 to +1) | -19 % (-47 to +8) |
| A | short | free | -8 % (-27 to +17) | -36 % (-51 to -8) | -35 % (-50 to -7) |
| A | long | ticket | +134 % (-1 to +596) | -11 % (-59 to +56) | -4 % (-59 to +75) |
| A | long | free | +29 % (-26 to +527) | -20 % (-27 to +4) | -18 % (-28 to +13) |
| B | short | ticket | +19 % (-1 to +44) | -26 % (-43 to -5) | -17 % (-32 to +3) |
| B | short | free | +11 % (-6 to +35) | -36 % (-51 to -16) | -26 % (-40 to -9) |
| B | long | ticket | -5 % (-36 to +71) | -17 % (-28 to -7) | -15 % (-26 to -3) |
| B | long | free | -0 % (-28 to +33) | -35 % (-43 to -31) | -32 % (-39 to -28) |
