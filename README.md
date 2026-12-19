# envkey-diff

Comparing `.env` files is usually done with `diff`, which prints secrets into your
terminal, your scrollback and your CI logs. `envkey-diff` compares the same files and
reports key drift and value changes while never printing a value.

## What it answers

- Which keys exist in `.env.example` but not in `.env` (or the reverse)?
- Which keys exist in both but hold different values?
- Is a key defined twice in the same file, so the last one silently wins?
- Which lines are not key assignments at all and will be ignored by most loaders?

For a changed value it prints the key, the value's shape (character count) and a
short SHA-256 fingerprint of each side. Two fingerprints that match mean the same
value; different fingerprints mean different values. The value itself never appears.

## Install

```bash
pip install .
```

Python 3.9 or newer, no dependencies.

## Use

```console
$ envkey-diff .env.example .env
- SMTP_PORT: only in .env.example
+ DEBUG: only in .env
~ DATABASE_URL: secret changed (<42 chars> -> <51 chars>, 6f1c2a90 -> 9b3d44e1)
1 only in .env.example, 1 only in .env, 1 changed, 12 identical
```

Flags:

- `--keys-only` compares key sets only, so a check can run without reading values.
- `--show-same` also lists keys whose values match.
- `--strict` exits 1 when anything drifted, for CI:

```yaml
- name: Check env drift
  run: envkey-diff .env.example .env --strict
```

## Library

```python
from envkey_diff import read_env_file, compare_env_files

result = compare_env_files(read_env_file(".env.example"), read_env_file(".env"))
print(result.summary())
for line in result.render():
    print(line)
```

## Limits

- The parser handles `KEY=value`, `export KEY=value`, single and double quotes and
  inline comments. It does not expand variables, so `${OTHER}` stays a literal string.
- Fingerprints are 8 hex characters of SHA-256. They prove two values differ; they are
  not a secret-store replacement.
- `is_probably_secret_key` is a heuristic over key names plus a placeholder list. Treat
  every value as sensitive and this is just an extra guard.

## Tests

```bash
python -m unittest discover -s tests
```

## License

MIT
