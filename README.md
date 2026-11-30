# Finding Similar Articles using LSH

Near-duplicate detection for a collection of news articles, built from scratch in pure Python with **shingling**, **MinHash signatures** and **Locality-Sensitive Hashing (LSH)**. No external libraries are needed.

Given a file of articles, the script prints every pair of articles whose estimated Jaccard similarity is **0.9 or higher**.

<p align="center">
  <img src="docs/pipeline.svg" alt="Pipeline: shingling, MinHash, LSH banding, filtering" width="100%">
</p>

---

## Table of contents

- [How it works](#how-it-works)
- [Repository structure](#repository-structure)
- [Dataset](#dataset)
- [Getting started](#getting-started)
- [Output](#output)
- [Parameters](#parameters)
- [Choosing b and r](#choosing-b-and-r)
- [Complexity and limitations](#complexity-and-limitations)
- [Ideas for improvement](#ideas-for-improvement)

---

## How it works

Comparing every pair of documents directly is expensive: for `N` articles that is `N(N-1)/2` comparisons on large sets of text. This project follows the classic three-step pipeline from *Mining of Massive Datasets* (Leskovec, Rajaraman, Ullman) to make it fast.

```
articles.txt
    │
    ▼
1. Shingling        text  ──►  set of character 3-grams
    │
    ▼
2. MinHashing       sets  ──►  compact signatures (120 hash values each)
    │
    ▼
3. LSH banding      signatures ──► candidate pairs (6 bands x 20 rows)
    │
    ▼
4. Filtering        candidate pairs ──► pairs with similarity >= 0.9
```

### 1. Shingling (`generate_shingles`)

Each line is split into an **article ID** and its **text**. The text is:

1. lowercased,
2. stripped of every character that is not a letter or whitespace,
3. turned into a set of overlapping **character k-shingles** with `k = 3`.

For example, `"the cat"` becomes `"the"`, `"he "`, `"e c"`, `" ca"`, `"cat"`.

`all_uniq_shingles` then builds the vocabulary of all distinct shingles across the corpus. These are the rows of the (implicit) characteristic matrix.

### 2. MinHash signatures (`permutations`, `generate_signatures`)

Instead of storing real random permutations of the rows, the script simulates them with hash functions of the form

```
h(x) = (a * x + b) mod c
```

where `c` is the smallest prime **greater than or equal to** the number of unique shingles, `a` is a random integer in `[1, c-1]` and `b` a random integer in `[0, c-1]` (`a` must not be 0, otherwise every shingle would hash to the same value). Because `c` is prime and `a` is non-zero, each function maps the rows to distinct values, just like a real permutation. A total of `b * r = 6 * 20 = 120` such functions are generated.

For each document and each hash function, the signature value is the minimum hash value over all shingles the document contains. The result is a `documents x 120` signature matrix. The key property: the probability that two documents agree on one MinHash value equals their Jaccard similarity.

### 3. Locality-Sensitive Hashing (`lsh_technique`)

The 120-value signature is cut into **b = 6 bands of r = 20 rows**. Each band of each document is hashed into a bucket (a dictionary keyed by the band's 20 values), and two documents become a **candidate pair** if they land in the same bucket in at least one band. This avoids comparing every pair of documents. Pairs that are very similar are very likely to collide in some band, while dissimilar pairs almost never do.

### 4. Similarity filtering (`jaccard_filtering`)

Every candidate pair is checked once more by estimating its Jaccard similarity as the **fraction of the 120 signature positions where the two signatures agree**, and only pairs at or above the **0.9** threshold are kept and printed.

---

## Repository structure

```
finding-similar-articles-using-lsh/
├── hw1_3.py       # Full pipeline: shingling, MinHash, LSH, filtering
├── articles.txt   # Sample dataset of 2,000 news articles (~3 MB)
└── README.md
```

---

## Dataset

`articles.txt` contains **2,000 news articles**, one per line. Each line has the format:

```
<article_id> <article text ...>
```

- The ID is everything before the first space (for example `t2904`).
- The rest of the line is the article body.

Some articles in the file are near-duplicates of each other (lightly edited copies), which is exactly what the pipeline is designed to find.

You can use any text file in the same one-article-per-line format.

---

## Getting started

### Requirements

- Python 3.x
- No third-party packages (only `sys`, `random`, `math` from the standard library)

### Run

```bash
git clone https://github.com/klarkent2022/finding-similar-articles-using-lsh.git
cd finding-similar-articles-using-lsh
python3 hw1_3.py articles.txt
```

The full dataset takes about **25 seconds** on a laptop. An optional second argument sets the random seed so runs are reproducible:

```bash
python3 hw1_3.py articles.txt 42
```

---

## Output

Each similar pair is printed on its own line as two article IDs separated by a tab:

```
<id_1>	<id_2>
<id_3>	<id_4>
...
```

Because the hash functions are random, a borderline pair can occasionally appear or disappear between runs (pass a seed to make runs repeatable). Pairs that are truly near-identical show up consistently.

### Results on `articles.txt`

The script reports these 5 pairs. Checked against the **exact** Jaccard similarity of the full shingle sets, they are exactly the 5 pairs in the dataset with similarity of 0.9 or more, so there are no misses and no false matches. The result was the same over several different seeds.

| Article 1 | Article 2 | Exact Jaccard similarity |
|-----------|-----------|-------------------------:|
| t8413 | t269 | 1.000 |
| t980 | t2023 | 0.996 |
| t3268 | t7998 | 0.991 |
| t1621 | t7958 | 1.000 |
| t448 | t8535 | 1.000 |

---

## Parameters

All parameters are set at the bottom of `hw1_3.py`:

| Parameter | Value | Where | Meaning |
|-----------|-------|-------|---------|
| `k` | `3` | `generate_shingles(filePath, 3)` | Shingle length in characters |
| `b` | `6` | `b = 6` | Number of LSH bands |
| `r` | `20` | `r = 20` | Rows per band |
| signatures | `b * r = 120` | `permutations(..., b*r)` | Number of MinHash functions |
| threshold | `0.9` | `jaccard_filtering(..., 0.9)` | Minimum similarity to report a pair |

---

## Choosing b and r

With `b` bands of `r` rows, the probability that two documents with Jaccard similarity `s` become a candidate pair is:

```
P(candidate) = 1 - (1 - s^r)^b
```

This is an S-shaped curve whose steepest point (the effective threshold) is roughly:

```
t ≈ (1/b)^(1/r) = (1/6)^(1/20) ≈ 0.91
```

<p align="center">
  <img src="docs/s-curve.svg" alt="S-shaped curve of candidate probability for b = 6 and r = 20" width="100%">
</p>

So with `b = 6` and `r = 20`, the LSH step is tuned to let through pairs that are about 90% similar or more, which lines up with the final `0.9` filter:

| Similarity `s` | P(candidate) |
|---------------:|-------------:|
| 0.70 | ~0.005 |
| 0.80 | ~0.07 |
| 0.90 | ~0.54 |
| 0.95 | ~0.93 |
| 0.99 | ~1.00 |

- Increase `b` (or decrease `r`) to catch more pairs (fewer false negatives, more candidates to check).
- Decrease `b` (or increase `r`) to be stricter (fewer false positives, faster filtering).

---

## Complexity and limitations

- **Signature building** is `O(total shingles x 120)`: each document's shingles are stored as a set and mapped to row numbers once, then hashed by every function.
- **Banding** is roughly linear in the number of documents, since candidates come from bucket collisions.
- The final check uses the MinHash estimate, so a pair right at the 0.9 boundary can occasionally fall on either side.
- The shingle size, band settings and threshold are set in the code.

---

## Ideas for improvement

- Verify candidates with exact Jaccard similarity on the shingle sets.
- Add command-line flags for `k`, `b`, `r` and the threshold.
- Vectorize the MinHash step with NumPy for much larger corpora.

---

## References

- J. Leskovec, A. Rajaraman, J. D. Ullman, *Mining of Massive Datasets*, Chapter 3: Finding Similar Items.
- A. Z. Broder, "On the resemblance and containment of documents", 1997.
