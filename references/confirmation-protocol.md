# Confirmation protocol: pre-population gate and template invariance

Use this protocol before any duplicate, populate, or media mutation on a native
copy. It replaces informal “go ahead” approvals with an explicit gate and a
repeatable invariant check.

## 1. Required inputs before planning

Collect these from the brief and active conversation before choosing layouts:

- `audience`: who reads the deck.
- `goal`: what the audience should understand or do after the deck.
- `topics`: ordered list of narrative topics; each topic becomes one or more
  slides.
- `requiredMedia`: assets that must appear, with intended slot role, intrinsic
  width/height, and fit rule (`contain` only).
- `themeOverrides`: optional explicit overrides; if absent, use the theme family
  tied to the chosen exemplar slide index.
- `openQuestions`: unresolved items that would change layout, media, or topic
  count if answered differently.

Do not start duplicate/populate while `openQuestions` contains items that would
change slide count, layout family, or required media.

## 2. Topic-to-slide mapping rule

One topic may span multiple slides, but within one slide there must be a single
primary topic. Multi-topic slides are allowed only when the chosen exemplar
supports multiple titled panels and the manifest records each topic explicitly.

Theme color must follow the exemplar slide range, not the topic subject alone.
If the user requests a background color, confirm whether they mean soft canvas
tint or highlight accent; this protocol treats the former as theme family and
the latter as optional accent.

## 3. Confirmation gate format

Present this gate to the user after the manifest draft is ready and before any
native mutation:

```
Deck: <name>
Audience: <audience>
Goal: <goal>

Topics:
1. <topic> — <layout family> — <theme family> — <media summary>
2. ...

Open questions:
- <question>

Approve this plan to proceed with duplicate and populate.
```

Record approval as a `ConfirmationGate` artifact with:

```json
{
  "planVersion": "<version>",
  "topicCount": 3,
  "slideCount": 5,
  "themeSummary": ["blue", "green"],
  "mediaSummary": ["2 images", "1 youtube"],
  "userApproval": true,
  "notes": "Confirmed by user on <date>"
}
```

Do not proceed with compile or mutation if `userApproval` is missing or false.

## 4. Template invariance rules

These are hard workflow gates, not suggestions:

- Bounding box: keep native exemplar position and size; do not resize, stretch,
  or recreate boxes.
- Font floor: body text minimum is `10.5 pt`; if content does not fit, split the
  slide instead of shrinking below the floor.
- Media fit: every authored image/video must use `contain`; letterbox is allowed
  and expected for landscape images inside square or portrait slots.
- Placeholder ban: remove all sample text (`Judul Slide`, `Judul Teks`,
  `Judul Pointer`, `text`, `image`, and poetic placeholder) before populate.
- Theme family: chosen exemplar index must match the requested theme family
  according to the native range table.
- Layout family: chosen exemplar index must match the required layout family for
  the content profile.

## 5. Visual confirmation requirements

After populate and after each repair pass, confirm:

- slide count and order
- one visual artifact per slide showing title, body, and media placement
- invariant check result passed for every slide
- no edits outside target slide IDs in batch operations

Do not claim completion from exit code, thumbnail list, or partial screenshots
alone.