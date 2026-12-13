# ASR evaluation report (speech-to-text)

Run: 2026-12-13 19:15   Clips: 5 of 5 scored
Endpoint: https://physiology-far-playstation-subscriber.trycloudflare.com/v1

**Overall WER: 641.2%   Overall CER: 891.9%**
(Lower is better. WER/CER are pooled over all words/characters, so longer clips count for more.)

| Language | Clips scored | WER | CER | Avg time |
|---|---|---|---|---|
| ha | 2/2 | 514.3% | 706.9% | 12.9 s |
| ig | 1/1 | 525.0% | 750.0% | 5.1 s |
| yo | 2/2 | 866.7% | 1278.9% | 5.9 s |

## Per-clip results

| Clip | Lang | WER | CER | Reference | Heard |
|---|---|---|---|---|---|
| yo_001.flac | yo | 1500.0% | 2357.1% | Báwo ni | awọn iyantimọ nipa awọn kemika, pepe bii wura, fadaka, ati kọpa atijọ, toripe alerinwọn ni iṣẹda ni ipo adayeba awọn kodẹleju lati wo wọn jada lati inu ilẹ pẹlu irinṣẹ atilẹba |
| yo_002.flac | yo | 550.0% | 650.0% | Mo fẹ́ ra ìwé | àwọn ará ìrànà olókọ́kọ bẹ̀rẹ̃ sí ní ṣe ewúré níbi ọdún 1500 sẹ́yìn ní o ké sáá gúrọ́sì |
| ha_001.flac | ha | 1100.0% | 1411.1% | Ina kwana | an kwatanta faretin gine-ginen da ke yin sararin samaniya, hunkunk, da ginshiƙi mai wulƙiya wanda aka bayyana ta gaban ruwan victoria habu. |
| ha_002.flac | ha | 280.0% | 390.0% | Yau rana ce mai kyau | dalibai sun bincike tushen motsi da kuzari yayin zaman dakin gwaje-gwaje na kimiyyar lissafi. |
| ig_001.flac | ig | 525.0% | 750.0% | Kedu ka ị mere | a kara rosby na adi obere karia karụmarụ na adikwa obere nke gbagbando n'ekwanye ugwu nye ụmụ ntụgharị nke ihe ndọta. |

## How to read this

WER counts whole-word mistakes; CER counts character mistakes and so is kinder to near-misses on spelling and tone marks. Both are normalised (lowercased, punctuation removed, diacritics kept) before scoring. The test set is small and the clips are short, so a single wrong word moves the rate a lot — read these as a directional signal, not a final grade, and expand data/test_sets/manifest.csv with longer, noisier clips to tighten the estimate.