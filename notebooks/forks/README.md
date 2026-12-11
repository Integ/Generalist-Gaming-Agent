# Forks of public notebooks (submission bases)

Pushed with `kaggle kernels push -p <dir>`; submitted with
`kaggle competitions submit generalist-gaming-agent -k adeleascloud/<name> -v <n> -f submission.parquet -m ...`.
At most 2 submissions can be scoring at once.

| dir | Kaggle kernel | What | Public reads |
|---|---|---|---|
| dosj34 | adeleascloud/gga-dosj34 | dosjannazirbayev/notebook47bfca4f36 (v34), unchanged | 0.359, 0.384, 0.323 |
| dosjc | adeleascloud/gga-dosj34c | dosj34 + coach think 1200/800 (was 2000/1300) | 0.365, 0.367, 0.366 |
| dosjd | adeleascloud/gga-dosj34d | dosjc + each game's first coach call thinks 300 tokens (**current base**) | 0.379, 0.426, 0.396, 0.386 |

All need the byod docker image in kernel-metadata.json (the kaggle-images one gave "CUDA unavailable").
Credits: dosjannazirbayev and the authors that notebook credits (kindasomethin, ozertuu, kozykappa, lightningv08, huikang, dfranzen, ...).
