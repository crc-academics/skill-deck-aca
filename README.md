# CRC Native Google Slides Skill

Skill untuk membuat presentasi **Code and Robo Champs (CRC)** langsung ke **Google Slides editable** dari duplikat master template resmi.

## Cara Install (Untuk Agent)

Kirim prompt ini ke agent kamu (Antigravity, Codex, Claude Code, atau Gemini CLI):

> Tolong install skill dari repo GitHub `https://github.com/crc-academics/skill-deck-aca` ke folder skills agent saya (`~/.gemini/antigravity/skills/crc-native-google-slides` atau `~/.agents/skills/crc-native-google-slides`).

Atau install manual via terminal:

```bash
# Untuk Antigravity (global)
git clone https://github.com/crc-academics/skill-deck-aca.git ~/.gemini/antigravity/skills/crc-native-google-slides

# Untuk Codex / agent berstandar .agents (global)
git clone https://github.com/crc-academics/skill-deck-aca.git ~/.agents/skills/crc-native-google-slides
```

Untuk update ke versi terbaru di kemudian hari:

```bash
git -C ~/.gemini/antigravity/skills/crc-native-google-slides pull
```

## Prasyarat

1. **Akses Master Template**: Akun Google kamu harus punya akses minimal **Viewer** (bisa *Make a copy*) ke [Academic Template CRC](https://docs.google.com/presentation/d/1FnQF3C46etGbUb-cV6eZ8hOod-HwTsdD5hH2haP-g4A/edit).
2. **Konektor Google Slides & Drive**: Aktifkan plugin/integrasi `gslides` dan `gdrive` (atau Google Workspace MCP/CLI) di agent kamu dan login dengan akun Google kamu.
