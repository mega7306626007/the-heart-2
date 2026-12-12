# Adding your poems to The Heart

All poems live in one file, `poems.json`. You don't touch `script.js` or `index.html` to add a poem.

## Add a poem

Copy this block into the `poems` list (mind the commas between poems):

```json
{
  "title": "Be My Lantern",
  "written": "2026-03-24",
  "lines": [
    "First line of stanza one,",
    "second line,",
    "",
    "First line of stanza two"
  ],
  "audio": "audio/be-my-lantern.mp3"
}
```

- `title` and `lines` are the only required fields.
- An empty string `""` in `lines` is a stanza break.
- `written` is optional (YYYY-MM-DD). It's shown on the card when present.
- `audio` is optional. Leave it out until you've recorded the poem (see `audio/README.md`).
- Poems show in the order they appear in the file, so put your strongest first.

## The placeholders

The three sample poems are marked `"placeholder": true`. The moment you add one poem of your own, they stop showing on the site. Delete them whenever you like.

## Before a poem goes up

The repo is public, so a poem is public as soon as it's pushed, even before the site redeploys. Hold back any poem you've sent to an anthology or publisher until you know their terms on poems published elsewhere.

## Check it locally

Opening `index.html` straight from your files can block `poems.json`, so serve the folder instead:

```bash
python -m http.server 8000
```

Then open http://localhost:8000.
