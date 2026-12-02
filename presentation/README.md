English | [한국어](README.KR.md)

# Results Presentation

An independent contest show that reveals the seven questions and each team's result, then presents the medal podium and final leaderboard. Results match the [published standings](../leaderboard/README.md).

## Run on Any Computer

Download [AI_AGENT_results_portable.zip](AI_AGENT_results_portable.zip), extract it and open `AI_AGENT_results.html` in a modern browser. Alternatively, download [index.html](index.html) and open it directly.

The HTML includes the poster illustration, Korean font, styles, result data and application code. No internet connection, login, installation, Python or local server is required.

## Present

1. Select **Start revealing results** on the opening screen.
2. The question title appears with all seven teams hidden.
3. Each click reveals the next team's O/X result, from Team 1 to Team 7. Running totals update as results are revealed.
4. Continue through easy, medium, hard and the four hidden questions.
5. Select **Start ceremony** to reveal the medal podium.
6. Select **Reveal final leaderboard** to display all seven teams beside the podium.

Button labels in the presentation are Korean. Equal scores use shared ranks: 라온 is first, 숀 and 오합지졸 share second, and 해밀 and 치킨 share sixth.

| Control | Action |
|---|---|
| Click / Space | Reveal the next result |
| Backspace | Return to the previous step |
| F / Full screen | Toggle full screen |
| Question selection | Jump to a question's unrevealed title screen |
| Sound | Enable or disable generated sound effects |
| Restart | Confirm and return to the opening screen |

Progress is stored in the current browser. Use Restart to present from the beginning.

## Edit and Rebuild

Edit `show.js` for content and results, `style.css` for appearance, and `template.html` for the document shell. Keep results consistent with `../leaderboard/results.json` and `../leaderboard/results.csv`.

```bash
python presentation/build.py
python presentation/package.py
python scripts/check_competition_tools.py
```

The build uses Python's standard library and the bundled font. The original competition poster is read from `../assets/poster.jpg`; the original image is displayed through an SVG viewport and CSS mask. The generated HTML and ZIP remain self-contained. Font notices are in [FONT-LICENSE.txt](assets/FONT-LICENSE.txt) and embedded in the HTML source.
