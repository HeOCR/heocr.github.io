# Do generated lines help a print reader that already has real ones?

**Yes. We trained the same Hebrew print reader twice: once on real lines only, and once on the same real lines plus computer-generated ones. The reader that had both made fewer character errors on both test sets we used. The gain is small, about one error in 500 characters. On the official publications the largest gain was in numbers.**

25 December 2026. Updated 30 December 2026: we added [what we tried next](#next). The result and its figures are unchanged. The reader that learned from both is heocr-reader-modern v1.1, which HeOCR still uses in version 0.4.29. The real-only reader was trained for this test and stays unreleased.

## The result

| Character errors (95% interval) | Official publications (P-mod-open) | Office documents (PH1), phone photos |
|---|---|---|
| Real and generated lines (v1.1) | 2.85% (1.98–4.59) | 0.33% (0.20–0.52) |
| Real lines only | 3.04% (2.19–4.77) | 0.53% (0.29–0.88) |
| **Real only minus both, in points** | **+0.19 (+0.09 … +0.31)** | **+0.20 (+0.07 … +0.38)** |

P-mod-open is 65 images of 31 pages from 14 documents. From PH1 we used the 27 phone photos of its 25 printed pages. In plain counts, the real-only reader made 1,774 errors against 1,661 in 58,290 characters of P-mod-open, and 210 against 132 in 39,825 characters of PH1.

On PH1's 25 scans, which weren't part of the rule, the real-only reader made 0.71% errors against 0.25% (+0.46, +0.16 … +0.85).

Two trainings never come out exactly alike. As a yardstick we used a second run of v1.1's recipe, on a list that differs by 190 of 594,255 lines. It made 2.92% and 0.37% errors, 0.07 and 0.04 points more than v1.1, and neither gap is clearly different from zero. The difference between the two readers is larger than that on both sets.

{{chart}}

**Inside HeOCR** the picture is the same. There, a line the reader is unsure of keeps another engine's text. The real-only reader made 2.67% errors against 2.49% on P-mod-open (+0.18, +0.07 … +0.32), and 0.54% against 0.35% on PH1 (+0.19, +0.06 … +0.39). This part ran on a development version of HeOCR, so these are not figures for a release.

## Where it helps

We had not made these comparisons part of the test's rule, so read them as pointers.

- **Numbers, on the official publications.** The largest gap there: the real-only reader missed 229 of 1,229 numbers, and v1.1 missed 131. That is 18.6% against 10.7%, or +8.0 points (+4.6 … +10.2).
- **English letters, in the photos of office documents.** The real-only reader missed 46 of 611 Latin letters, and v1.1 missed 7: +6.4 points (+2.5 … +11.0).
- **Words.** The real-only reader got 1.0 point more words wrong on P-mod-open (+0.5 … +1.4) and 0.5 on PH1 (+0.1 … +1.0).

By kind of image on P-mod-open, only the photos show a difference by themselves:

| Real only minus both, in points | Difference | 95% interval |
|---|---|---|
| Phone photos | +0.31 | +0.14 … +0.62 |
| Scans | +0.14 | −0.14 … +0.41 |
| Clean images made straight from PDFs (3 documents) | −0.07 | −0.46 … +0.03 |

## What the readers learned from

- **Real lines: 260,583.** “Real” means that the image came from a real page of paper. It doesn't always mean that we found the page that way. Almost half the lines (123,858) are from published statistical tables that were printed and then scanned. Next come old books and Knesset records. 4,417 lines are from forms, letters and notices that we invented, printed, and scanned or photographed, and 4,422 from other sheets we printed ourselves. The exception is 9,618 clean images made straight from public PDFs, with no paper in between.
- **Generated lines: 333,672**, from invented documents that our generator drew to look like phone photos. Another part was drawn during training, in open fonts. Together, generated lines were 47% of what v1.1 saw.
- **Apart from the damage described below, everything else was kept the same:** the network, the number of steps (14 million samples) and the mix of real sources.

## What we tried next

After this test we trained two more readers of the same size, on real and generated lines together. This time we added real lines, mostly from official publications, and changed the mix.

- **Official publications:** the first of the two read them better than v1.1, by a small but clear margin. For the second, the gain wasn't clear.
- **Phone photos of sheets we printed ourselves:** both read them slightly worse than v1.1. Most of the extra errors were spaces.

We don't release a reader that is worse on one kind of page, so v1.1 stays. We compared these readers on our internal development sets, which we use for choosing models, and not on the two test sets above. That's why there are no figures here. More than one thing changed in each training, so this isn't a clean test of real lines against generated ones.

## What this doesn't show

- **Each reader was trained once.** The gap between two runs of the same recipe is a single example, not a measured spread.
- **The real-only reader saw each real line about twice as often,** 54 times against 28, because both had the same number of steps.
- **The hardest damage was not dealt out identically.** Curled pages, side shadows and motion blur went to lines drawn during training in v1.1, and to real lines in the other reader. They reached about 11% and 12% of the samples.
- **PH1 may favour generated lines a little.** 10 of its 25 pages use typefaces that were first held out for it, and our generator has since drawn some of those.
- **It says what these generated lines add to these real ones.** It doesn't say whether more real lines could replace them. The two later readers don't answer that either, because they learned from generated lines too.
- **Both sets are small.**

## How we tested

We wrote down the comparison and its rule before training. Each set was read once for this comparison, and we would have published the result either way. The rule: the whole 95% interval had to be on one side of zero, and the difference had to be larger than the gap between the two runs of one recipe. The intervals come from 5,000 random draws, of whole documents on P-mod-open and of whole pages on PH1. We chose documents over pages for P-mod-open after training, but before any test page was read. Drawn by pages, the difference there is +0.19 (+0.04 … +0.35), so the outcome is the same.

The main figures measure the reader without the text HeOCR takes from another engine when the reader is unsure. Other rules still kept that engine's text in about 2% of the lines, about equally for both readers: 70 and 73 of about 3,350 lines on P-mod-open, and 35 and 38 of 1,593 on PH1, photos and scans together. Order on the page isn't counted, because both readers get the same page layout. No image from either set is in the training lists.

The sources of v1.1's training lines are listed in [its notice](https://github.com/HeOCR/heocr/blob/main/src/heocr/models_data/NOTICE.heocr_lines_modern). For handwriting we asked the opposite question: [can a reader learn without real lines?](synthetic-handwriting.html)
