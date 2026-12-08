# Changelog

Versions before 1.11.2 were not published as source code.

## 1.12.0

- The **Watcher** switch now only means "accept matches automatically". A tooltip on the switch says so. The
  app connects to the League client right from the start, so the phone works without it.
- Phone: with the Watcher off, "Match found" shows **Accept** and **Decline**. With the bell on, the phone
  plays its sound and (on Android) vibrates as before.
- Phone: after the game, **Play again** takes you back to the lobby of the same mode, once the client shows
  the result.
- Fixed: in ARAM and ARAM: Mayhem the phone showed every champion instead of your 2-3 champion cards. It now
  reads the cards from the client's own list and offers only those.

## 1.11.3

- The installed app now carries the license texts of everything it bundles (Python, the packages, Microsoft's
  WebView2 libraries, Tabler Icons) in the folder `licenses` next to the app.
- The two notification sounds are named as not being under the MIT license: they belong to the app and must
  not be passed on as separate audio files.
- README: the app is in development and has been submitted to Riot Games for review; Riot has not approved it.
- The app itself behaves as before.

## 1.11.2

- Phone: a tap on **Lock in** or **Ban** now names the turn it was meant for. If your turn has changed in the
  meantime (the ban is over, now it is the pick), the tap is refused instead of landing on the other turn.
- Phone: a lock-in or ban only counts once the League client itself reports it. The app reads champ select
  back for up to a second. If the client does not show it, the phone says "Not locked in" or "Not banned" and
  you can tap again right away.
- The source code is public under the MIT license.

## 1.11.0

- Phone: a bell switch at the top of the page. Switched on, the phone plays a sound and (on Android) vibrates
  when a match is found and, shorter, when it is your turn to ban or pick. The screen stays on while the bell
  is on. The bell is always off when the page opens. It only works while the page is open and visible.
- Fixed: in ranked and draft, the phone offered to ban during the planning phase, when the client does not
  accept a ban yet. Banning now appears when the ban phase really starts.

## 1.10.1

- The app comes in German and English. It starts in the display language of Windows, "DE" and "EN" in the
  title bar switch the window, the history and the phone page together.
- The chosen language is remembered for the next start. It is the only setting the app keeps.
