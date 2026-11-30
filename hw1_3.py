import sys
import random
import math
from collections import defaultdict
from itertools import combinations


def generate_shingles(file_path, k):
  with open(file_path, "r") as f:
    lines = [line for line in f.read().splitlines() if line.strip()]

  docs = []
  for line in lines:
    parts = line.split(" ", 1)
    doc_id = parts[0]
    text = parts[1].lower() if len(parts) > 1 else ""
    text = "".join(ch for ch in text if (ch.isalpha() or ch.isspace()))
    shingles = set(text[j:(j + k)] for j in range(len(text) - (k - 1)))
    docs.append([doc_id, shingles])

  return docs


def all_uniq_shingles(docs):
  output = set()
  for doc in docs:
    output |= doc[1]
  return sorted(output)


def is_prime(n):
  if n < 2:
    return False
  for i in range(2, int(math.isqrt(n)) + 1):
    if n % i == 0:
      return False
  return True


def permutations(n, num_of_signatures):
  # Simulate random row permutations with hash functions h(x) = (a*x + b) mod c,
  # where c is the smallest prime >= n. a must be non-zero, otherwise every row
  # hashes to the same value and the "permutation" is useless.
  c = max(n, 2)
  while not is_prime(c):
    c += 1

  all_permutations = []
  for _ in range(num_of_signatures):
    a = random.randint(1, c - 1)
    b = random.randint(0, c - 1)
    all_permutations.append((a, b, c))

  return all_permutations


def generate_signatures(docs, uniq_shingles, all_permutations):
  row_of = {shingle: r for r, shingle in enumerate(uniq_shingles)}

  signature_matrix = []
  for doc in docs:
    rows = [row_of[s] for s in doc[1]]
    signature = []
    for (a, b, c) in all_permutations:
      signature.append(min(((a * r + b) % c for r in rows), default=math.inf))
    signature_matrix.append(signature)

  return signature_matrix


def lsh_technique(signature_matrix, b, r):
  # Hash each band of each signature into a bucket; documents that share a
  # bucket in at least one band become candidate pairs.
  index_candidate_pairs = set()
  for band in range(b):
    buckets = defaultdict(list)
    for doc_index, signature in enumerate(signature_matrix):
      buckets[tuple(signature[band * r:(band + 1) * r])].append(doc_index)
    for members in buckets.values():
      index_candidate_pairs.update(combinations(members, 2))

  return sorted(index_candidate_pairs)


def jaccard_filtering(docs, signature_matrix, index_candidate_pairs, threshold):
  # Estimate Jaccard similarity as the fraction of signature positions where
  # the two MinHash signatures agree.
  similar_pairs = []
  for (i1, i2) in index_candidate_pairs:
    sig1, sig2 = signature_matrix[i1], signature_matrix[i2]
    agree = sum(1 for x, y in zip(sig1, sig2) if x == y)
    jaccard_sim = agree / len(sig1)
    if (jaccard_sim >= threshold):
      similar_pairs.append([docs[i1][0], docs[i2][0]])

  return similar_pairs


if __name__ == "__main__":
  if len(sys.argv) < 2:
    print("Usage: python3 hw1_3.py <articles_file> [seed]", file=sys.stderr)
    sys.exit(1)

  filePath = sys.argv[1]
  if len(sys.argv) > 2:
    random.seed(int(sys.argv[2]))

  docs = generate_shingles(filePath, 3)
  uniq_shingles = all_uniq_shingles(docs)
  b = 6
  r = 20
  all_permutations = permutations(len(uniq_shingles), b*r)
  signature_matrix = generate_signatures(docs, uniq_shingles, all_permutations)
  candidate_pairs = lsh_technique(signature_matrix, b, r)
  similar_pairs = jaccard_filtering(docs, signature_matrix, candidate_pairs, 0.9)

  for (id1, id2) in similar_pairs:
    print(id1 + "\t" + id2)
