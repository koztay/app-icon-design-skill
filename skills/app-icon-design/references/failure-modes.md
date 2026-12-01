# Failure modes: how AI-drawn icons go wrong

These are recurring, observed mistakes, most of them from real runs that produced icons the client called worthless.
Read the list before building and again before each review. Each has a tell you can check on the sheets.

## Concept

**1. The default set.** Asked for alternatives, the model produces: the initial in a geometric sans, a play triangle
(or the category's obvious glyph), a simplified piece of the app's UI, and "the initial drawn as one line". These are
the first ideas anyone has, so they are also what the weakest competitors ship.
*Tell:* each concept can be described without mentioning anything specific to this app.
*Fix:* write the ownable twist into every concept line before drawing. No twist, no build.

**2. The UI as icon.** Guide rows, poster cards, a selected tile with a frame, a progress bar. It feels relevant
because it comes from the product, but at 60 pt it is rectangles.
*Tell:* shapes running off the canvas edge; more than five rectangles.
*Fix:* take the UI's colour and mood, never its layout.

**3. Explaining instead of identifying.** Globe plus film strip plus TV plus letter. Each added object halves the
size of the others.
*Fix:* one subject. If the old icon had four, the redesign keeps the one with equity.

**4. No category cue on an unknown brand.** A bare monogram works for Netflix because the brand is known. For a small
app, a blind reviewer cannot tell a media player from a bank.
*Fix:* build the cue into the mark's form (a hybrid), or accept the risk knowingly and say so to the user.

**5. Matching the shelf.** Blue because the competitors are blue; a TV because they show TVs.
*Tell:* the audit's "N of M direct competitors already use this ground".

## Form

**6. Timid scale.** The mark floats at 40–50 % of the canvas with generous margins, as if on a business card.
*Tell:* audit "the mark spans only…"; on the peer sheet the neighbours look bigger.
*Fix:* 55–80 %. When unsure, go larger.

**7. Thin and wiry.** Outlines, hairline rings, monoline letters, a "refined" 8 px highlight stroke.
*Tell:* audit hairline and thin-detail warnings; the 29 px ladder step is a smudge.
*Fix:* fills, not strokes. Minimum part thickness 2.5 % of the canvas.

**8. Ghost decoration.** A low-opacity wireframe globe, grid or ring behind the mark to add "richness". It reads as
dirt at small sizes and as indecision at large ones.
*Fix:* delete it, or promote it to a real, solid part of the idea.

**9. Stock letterforms.** An M made of five straight strokes at default weight. Indistinguishable from a font.
*Fix:* give the letter a construction idea: facets, a fold, a cut, unusual mass, a shared edge with a second reading.

**10. Geometry by eye.** Coordinates typed approximately, so angles nearly match, stems nearly align and the mark is
nearly centred.
*Fix:* compute. Derive every point from a few parameters (see the generator pattern in `svg-materials.md`).

## Light and colour

**11. Flat by default.** One fill for the ground with a token top-to-bottom gradient, one fill for the mark. It is
not a style choice, just where the model stopped.
*Tell:* audit "completely flat" or shading near zero; on the peer sheet the icon looks like a placeholder.
*Fix:* choose one depth device from `icon-craft.md` §5 and build it properly.

**12. The opposite: effects soup.** Bevel, glow, gloss, inner shadow and a reflection, all at once.
*Fix:* one device, one shadow, at most one highlight.

**13. Mud.** Mid-value browns, olive golds, grey-blues; dark faces that differ by a few percent. A reviewer calls it
"dirty" or "muddy" immediately.
*Tell:* audit muddy-ground warning; facets you cannot tell apart at 120 px.
*Fix:* spread values across the whole range; keep hue constant within a material; push grounds to an extreme.

**14. A gradient that reads as a mistake.** A small dark-to-darker gradient on one face looks like banding or a
smudge, not light.
*Fix:* a gradient should either be clearly visible as light, or be absent.

**15. A background that fights the mark.** A bright hotspot directly behind a dark mark makes the mark read as a hole.
*Fix:* light the ground from above the mark, or keep the ground even.

## Judgement

**16. Judging at 1024.** Everything looks acceptable alone at full size.
*Fix:* decisions are made on `home.png` and `peers.png` only.

**17. Reading your intent into the pixels.** You know the bars are a TV guide; a stranger sees a brick wall.
*Fix:* describe literally what is visible at 60 pt before judging; use the blind review.

**18. Declaring victory after one round.** The first render that "looks fine" is usually round one of three.
*Fix:* a round is finished only when every sheet has been opened and the work list written.

**19. Grading on a curve.** "Good for an SVG" is not a standard. The standard is the benchmark row.

**20. Presenting variants as concepts.** Three colourways of one mark are one concept; shown together in a blind
sheet they announce "work in progress" to the reviewer.
*Fix:* concepts differ in idea. Variants come after a direction is chosen.

**21. Initial fixation.** Every concept is the app's first letter in a different costume. *Fix:* at most one letter
concept in the final three; source the rest from the name's meaning, the benefit, or a pure form.

**22. Prop on a letter.** A film-strip M, a letter studded with marquee bulbs, a letter under a projector beam: a
category cliché attached to a monogram to "say video". It reads as clip art at any level of polish. *Fix:* no
category props; a cue may only be the mark's own geometry.

**23. Passing a soft gate.** Ranking in the upper half of a sheet padded with weak shelf icons, or presenting work
that failed because "three rounds are done". *Fix:* blind sheets hold benchmarks only; a fail is a fail, and failed
work is never shown as an option.

**24. Handsome and meaningless.** After being told "no letter, no props", producing arches, rings, pyramids, animals:
well-rendered shapes with no link to the app. *Fix:* every concept carries a one-sentence visible reason tied to
the function or the name; the blind reviewer must guess the category from the mark.

**24b. The wrong letter.** Simple closed forms read as letters: a ring is an O, an arch an n, a wave an N or S. On
an app whose name starts with another letter that is a misprint. *Fix:* in the literal description step, write
which letter the mark could be taken for; if it is not the initial, drop it.

**25. Designing by prohibition.** A brief or a rule list made only of bans leaves nothing but the meaningless. The
category's vocabulary (letter, play form, screen) is what the benchmarks use. *Fix:* use it with an ownable twist.

**26. Finishing before asking.** Three polished rounds on directions the user would have vetoed in ten seconds.
*Fix:* show the silhouette sheet and ask which directions to pursue before polishing.

**27. One surface for every candidate.** All concepts rendered as metallic gold on black: the reviewer flags the
surface as stock in every review and the round cannot tell a bad concept from a bad finish. *Fix:* vary the
surface across candidates, include a flat version, and re-test a promising silhouette flat before killing it.

**28. An uncalibrated gate.** A sheet with no controls fails everything, real professional icons included (or passes
everything). *Fix:* read results against the pro and shelf controls in the key file.

**29. Over-specified image prompts.** A paragraph of hex values, "vector", "clean", "app icon" and prohibitions
yields flat stock shapes; one sentence naming a real material ("an origami M in amber paper") yields an object.
*Fix:* short physical prompts; vary the material, not the adjectives.
