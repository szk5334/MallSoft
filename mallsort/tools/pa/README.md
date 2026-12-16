# The PA's announcements

Made-up overhead announcements for Stockroom's PA (☰ → Options → PA), spoken with Kokoro into clean clips. The game
garbles them live (`src/view/pa.js`); nothing here changes how they sound in the game except the words.

Needs the ATC tool's Kokoro model (`../atc/fetch_models.sh`) and its requirements.

    python3 pa.py script -o lines.json                         # 112 live pages, 28 recorded messages (seed 136)
    python3 pa.py speak lines.json -o clips --opus --part 0/2   # and --part 1/2 in a second process
    python3 sample.py measure                                  # the PA's loudness, from the game's own code
    python3 bank.py lines.json clips --lufs -6.3               # clips to music/pa/, src/data/pa.js
    python3 sample.py run OUT --clips 3,6,17 --feed 17 --music ../../music/muzak/02.webm --pa 3

- **Live pages**: employees on the store phone. A name or "Attention shoppers", the ask, often said twice, sometimes a
  thank-you: price checks, register backup, clean-ups, customer assistance, carts, calls holding, keys, carry-outs,
  headlights. Harmless made-up codes only ("code three", "code seventy five"); no emergency codes.
- **Recorded messages**: one store voice: specials, closing times, the bakery, thanks for shopping.
- Departments and goods come from the game's own pictures; names, registers, aisles and plates are invented.
- `sample.py` renders from the built page at `SR_URL` (default `http://localhost:8765/index.html`).
