# Phase185 pre-score freeze

All 2704 directed pair costs across two families/two conditions computed with byte-identical Phase161 replay source (Git SHA 5bd3c9f67d9aa075075f073f8a8e9e35918d7f39), Node v22.16.0, all caches 676 pairs, no new fitting. SHA256:
- prep185.py 1e0572df19a994e5425ad7b15de8e18a7be454b06f1961898bcff044f952e09c
- replay185.cjs 46b7edb2672e6d97e226cd572853dd2c032553aff5baf4d917828b7f61023b2a
- score185.py 32460d380a6a8f66d08321bc286b72fdb8d48747d15acadaa7bd62b003544f08
- fit.json b6ad17b11c93689d5ba0cfa46716c9d2f71189a09d7b2266d460e047c728e706 (selected frozen fit fields)
- clean_latin.f64 fe5242e37bc657dcc9d35e7ec2ce6fd5357460016e3d834c32675bc819daaa89
- clean_braille.f64 3cd76254dce8bf1b55178361a99d46136ddf2751719a9aca6dfe51343958565f
- blur_latin.f64 8dc9cecb402831f9a58d9431e3bbe75f2a795a166e20796b0459c9a7bfaed044
- blur_braille.f64 dd079ae55a7dcdf1d62910e02b5beb8f10d7f3085cbc852e8eb7ee453a660945
- blur_braille.json 3ab850c4da229529506fc585453f6c49cd782d599829c59c63391d9047f6ecb1
- blur_latin.json 80d250a6bf2fc8da919a6573ab77b0b1470789026542f5f858648100e8c973f1
- clean_braille.json ba667d9f37b5c1511983af1223291286badf3c55e389bb2246855eb3198d494a
- clean_latin.json c752c5a4f31b2ce666fb7f6e7cfd651033880cad3e418a2cead46926745b85be

DINO intact uses frozen Phase184 prediction hashes from PRESCORE.md; calibration and all fixed model classes exactly per Phase185 protocol. No Phase185 outcomes scored yet. Only already-exposed Loomis valid rows; all reserves and acceptance-v1 untouched.
