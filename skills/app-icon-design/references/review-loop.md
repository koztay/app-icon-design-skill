# The review loop

Icon quality comes from rounds of looking, not from the first drawing. This file fixes how a round runs so that
looking cannot be skipped or done kindly.

## 1. One round

1. **Render and audit.** `icon_audit.py` on every candidate. Resolve every FAIL. Read every WARN and either fix it or
   write one line on why it stands.
2. **Build the sheets.** `icon_lineup.py` with the fetched competitors.
3. **Open `home.png`.** Before judging, write for each candidate a literal description of the 60 pt tile, as a
   stranger would give it: *"black square, wide gold M, right half darker"*. No intent, no concept names.
   Then answer:
   - Can I find it without reading labels? On both wallpapers?
   - Does the literal description contain the idea? If the idea is "TV guide" and the description is "grey bricks
     with a white line", the idea is not on the tile.
   - At 29 px, is it still this icon and no other?
4. **Open `peers.png`.** For each candidate against its neighbours:
   - Scale: is my mark as large as theirs?
   - Finish: do theirs have a designed ground, a clear light, crisp edges where mine has defaults?
   - Would a stranger guess which icon in the row was not made by a large company? If yes, name what gives it away.
5. **Open `shelf.png`.** Where does the eye land first? Does any candidate look like a neighbour? Would you tap it?
6. **Write the work list.** Three to six concrete changes per surviving candidate, each tied to something seen
   ("mark 59 % wide, neighbours ~75 %: widen to 68 %"). Drop candidates that need a new idea rather than a fix.
7. **Apply and repeat.** New folder per round, so rounds can be compared.

Every judgement in the final message to the user must trace back to a sheet you opened in the last round.

## 2. What usually changes between rounds

- Round 1 → 2: scale and weight go up; decoration comes off; the ground gets designed; muddy values get separated.
- Round 2 → 3: the idea gets sharper (a category cue is built in, a twist is exaggerated); small-size breakage is
  fixed; colourways are tried on the strongest form.
- If round 3 still looks like a draft on the peer sheet, the concept is the problem. Go back to concepts instead of
  polishing.

## 3. Blind review

Your judgement of your own icon is the least reliable input in the process. A reviewer who has no idea which icons
are yours corrects that at low cost.

**Build the sheet.** `icon_lineup.py` writes one `blind-<candidate>.png` per candidate: that candidate mixed among
the benchmarks, numbered, unlabelled, with a matching key file. Fetch at least ten benchmarks so the sheet
contains no weak shelf icons: beating those proves nothing. Review each candidate on its own sheet; several drafts of
one idea on the same sheet give themselves away as drafts.

**With a subagent tool** (Claude Code: the `Agent`/`Task` tool with a fresh general-purpose agent, not a fork). The
reviewer must receive only the image path and this prompt. Do not mention the app, the concept or which number is
yours; do not let it read the key.

> You are an experienced app-icon art director doing a blind review. Open exactly one image with your file-reading
> tool and judge only what you see: `<absolute path to blind-….png>`. Do not open any other file in that folder and do
> not search the web. The image shows numbered, unlabelled app icons from the `<category>` category. Some are from
> large companies, some from small developers, some may be unreleased drafts.
>
> Report tersely:
> 1. Rank all icons from most to least professionally designed (craft, not brand fame), one short reason each.
> 2. Which numbers look amateur or unfinished, and exactly what gives them away.
> 3. For each icon you do not recognise as a famous brand and that is in your upper half: describe literally what you
>    see, what letter or object it reads as, what the app seems to be for, two concrete weaknesses, and the one
>    change that would most improve it.
> 4. On a phone Home Screen, which three would your eye go to first?
> 5. Are there any that were most likely not made by a professional design team (clip-art props, decoration stuck
>    onto a letter, repeated small parts, default-looking gradients)? There may be none or several.
> Be blunt; flattery is useless here.

Run reviews for different candidates in parallel. Then open the key and read the result:

Read the result against the controls in the key file, never as an absolute place:

| Result | Meaning | Do |
|---|---|---|
| Below any shelf control | **Fail** | Worse than the ordinary competitors. New concept or a real repair |
| More than one place below the lowest pro control | **Fail** | One repair round with the "one change"; a second failure kills the concept |
| Listed as amateur while no pro control is listed | **Fail** | Fix the stated giveaway; if it is a prop or the idea, new concept |
| Listed as amateur together with a pro control | Noise | The reviewer is marking "unknown", not "amateur". Use the description, ignore the listing |
| Confidently read as another category, or as a letter that is not the app's initial | **Fail** | Dead concept |
| Above all shelf controls, level with the pro controls | Pass | Note the weaknesses as the honest risks you tell the user |
| Pro controls rank below shelf controls | Unusable review | Re-run once with another seed; report it |

Do not require the reviewer to guess the category from the mark: a ribbon N, a mountain and a cone do not say
"video" either. Require only that it is not mistaken for something else.

The reviewer's *description* is the most valuable part: it is what a stranger sees. If it describes a bow tie and you
drew an M, believe the bow tie. Its *diagnosis* of weaknesses is usually right. Its *proposed fix* is one option;
you know the brief and it does not.

**Without a subagent tool** (cold read). Finish the round, do some unrelated step (write the analysis, export files),
then open only the blind sheet and answer the four questions above in writing, for all numbers, before opening the
key. It is weaker than a separate reviewer, so apply it more strictly: any hesitation about your own tile counts as
a finding.

One review per round is enough. Do not keep re-running until a review is kind, and do not argue with a fail: the
gate exists because the audit and your own eye both pass work that a stranger sees as amateur.

## 4. When to stop

Stop and present when, for at least two candidates built on different ideas:

- the audit is free of FAILs and of unexplained WARNs;
- on `home.png` you find each instantly on both wallpapers and at 29 px;
- on `peers.png` you cannot name anything that marks it as a draft;
- the blind review passes it when read against the sheet's controls (§3).

If no candidate meets this, do not present candidates. Say in the first sentence that nothing passed, show the best
failure labelled as such with the reviewer's words, and propose new concepts or a human designer for the final art. An honest "this is the weak point" is worth more to the user
than a confident icon that fails on their phone.

## 5. Presenting

Lead with the sheets. For each concept give:

- the idea in one sentence;
- why it fits this app and this shelf, citing the analysis (one or two lines);
- the blind review's verdict in one line, including the main weakness;
- one honest risk.

End with a recommendation and what the next step would be for each choice (which variants, which platforms).
