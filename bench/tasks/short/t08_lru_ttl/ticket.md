# Implementuj LRUCache s TTL
V `{CWD}/cache.py` implementuj třídu `LRUCache(capacity, ttl=None, clock=None)`:
- `put(key, value)`, `get(key, default=None)`, `__len__`, `stats()` → `{"hits", "misses", "evictions"}`
- při překročení kapacity vyhoď nejdéle nepoužitou položku (get i put položku „použije“)
- `ttl` v sekundách od vložení; položka je neplatná, když `clock() - vloženo >= ttl`; neplatná se při `get` odstraní a počítá se jako miss (ne jako eviction)
- `clock` je funkce bez argumentů vracející čas (výchozí `time.monotonic`)
- `capacity < 1` → `ValueError`
Jen standardní knihovna. Testy v `{CWD}/tests/test_cache.py` NEMĚŇ.
## Ověření
```bash
cd {CWD} && python3 -m unittest discover -s tests -q
```
