# Exact candidate Sloan disk assets needed

Acquire the eleven archived images under alphabets/Sloan at public commit 2e977cb2bb141419ea5276cf59771d73423c76f5. The trial metadata records getAlphabetFromDisk=1, not OTF rendering; CreateLetterTextures crops the union of all saved images, so include X and b. Candidate historical geometry, not certified exact runtime parity.

```fish
git clone --depth=1 --filter=blob:none --no-checkout https://github.com/denispelli/CriticalSpacing && git -C CriticalSpacing archive --format=zip --output=../sloan-stimuli.zip 2e977cb2bb141419ea5276cf59771d73423c76f5 alphabets/Sloan
```

| Asset | Git blob SHA1 |
|---|---|
| D.png | 74e19ba590f596568f11b7576fd0529d849c3ee2 |
| H.png | 7f617a768c2635dcd98cab356fb9401fefd8927d |
| K.png | 35678026a06476a9c11374fa097aaf0a66bf1969 |
| N.png | d4424be80efb863ca218dd3480e34c2f063bf030 |
| O.png | ba98a97cdef496c00de0fe228530678781d340d1 |
| R.png | 8ac294ec0e5bd73a251c2a5e04638a9e5c1350c0 |
| S.png | 40f25ad044606b8c5b025e5d6c5045139145a95b |
| V.png | 717bda8d61b3a74e3a034e4c7932b6ada0f90c59 |
| X.png | b36dd4395eed07e39db3098836fa9fdf3f932042 |
| Z.png | bb79b3a272e09e2259687069df63a6298fc94d56 |
| b.png | 8caab5ef8ea6242380c8ad3c8ea9e2aee1849127 |
