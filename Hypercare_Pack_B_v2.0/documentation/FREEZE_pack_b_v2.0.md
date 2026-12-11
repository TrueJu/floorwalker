# Freeze pack B v2.0

- **Frozen:** 12 Nov 2026, 20:38 (Zurich). From now on nobody changes pack B v2.0 or B-base v2.0.
- **Version:** pack B v2.0 (`pack_b_v2/`, 56 entries) and B-base v2.0 (`pack_b_v2_base/`, 52 entries, without the planted errors).
- **Review:** 3 Gemini findings; 1 accepted (WG-05), 2 rejected (`review_b_v2.md`). The accepted fix is in both folders.
- **Pack B v1.0** stays frozen as the pilot (`FREEZE_pack_b_v1.0.md`, `archive_v1_pilot/`).
- **Check later:** `python tools/verify_freeze.py FREEZE_pack_b_v2.0.md` → every line OK. The combined value = `sha256sum <folder>/*.md | sha256sum`.

## sha256 pack_b_v2 (v2.0)
```
728edc6341bd762a66eec16b8b2ea63820cc5985cbca94bfbaab5ffc4cb2218f  pack_b_v2/01_was_hat_sich_geaendert.md
184f20e295a39cb044bbce5c100443ebc2005ad714d85998ff21c12e00c467f4  pack_b_v2/02_anleitungen.md
03026909896d2c1e6fe9f5108460f6e48561cd9ed954b27d32352b0cbde44edc  pack_b_v2/03_bekannte_probleme.md
5a66ba2e625d31eb7cbadaf73bc3c939645bcd8e8aff0bf6da029ce7a2777f3f  pack_b_v2/04_kontakte.md
41b6c7c4f68dd7085f57392240e10eb01d34990c016f45dd4bc2c98db6ff20fa  pack_b_v2/05_programmliste.md
```
Combined: `fb247b59742637fd8aef44eebc565a93af21a74fcdadbd845eaff1d5f1bf40bb`

## sha256 pack_b_v2_base (v2.0)
```
728edc6341bd762a66eec16b8b2ea63820cc5985cbca94bfbaab5ffc4cb2218f  pack_b_v2_base/01_was_hat_sich_geaendert.md
73cb9603eaf123432e3f2cd424a80f6423e653588e285bdca5d9a2fc972e1182  pack_b_v2_base/02_anleitungen.md
03026909896d2c1e6fe9f5108460f6e48561cd9ed954b27d32352b0cbde44edc  pack_b_v2_base/03_bekannte_probleme.md
3517f9e06fa59df9730dc4f5a8b74b41ac856a792749394fc4ba0c0f235523a6  pack_b_v2_base/04_kontakte.md
41b6c7c4f68dd7085f57392240e10eb01d34990c016f45dd4bc2c98db6ff20fa  pack_b_v2_base/05_programmliste.md
```
Combined: `2aca5e53c262a174250152e36a78ffc9ad5f6a5c9976a11e33ab5b0362aefb2c`

## Related files
```
60169851f8bc34872da3f33b95fb701191a4c6ed4eefc4d8dd0d5388ea008c00  imperfection_key_v2.md
ee0dc3dcbc92a7eecf32386ac17bfebb216d8c69500e93ad1cd4ae392666bd32  imperfection_key_v2.json
968a34e03030e91d6f5473520cd81d16bd7d18b0dbb79c5785304d8be5660f0f  provenance_b_v2.md
e4a910f7cb63ae97205fa56a4c30e91e34c7667bf28adc80cf86d15b2587a04e  gen_log_v2/00_configuration_accepted.csv
b489ef63b21f0f1829e4e13813629e89f263977eaccf55758824aba5168ea83b  gen_log_v2/config_as_facts.csv
2ab04d4c017ed4b5e85b93e033503c7c90eb5cb638dc58713a6a5b4eb75a07c3  input_b_v2/facts_b.csv
```
