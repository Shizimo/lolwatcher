# League Watcher

A small Windows app for League of Legends. It accepts the ready check for you and, if you like, puts champ
select on your phone.

Download and live demo: **https://lolwatcher.com**

- **Accepts matches:** with the **Watcher** switched on, it accepts the ready check in every game mode. With it
  off, you accept or decline yourself, on your phone or in the client.
- **Sleeps in game:** from the loading screen on, the app has no connection to the League client at all. After
  the game it wakes up and waits for the next match.
- **Phone (optional):** watch champ select live on your phone, search, pre-pick, lock in and ban champions,
  change summoner spells and the rune page, choose your card and swap from the bench in ARAM, create a lobby
  and invite friends, accept the match, and "play again" after the game.
  The phone opens a page in its browser, no app to install.

The app comes in German and English.

## Install

1. Download `League-Watcher-Setup-<version>.exe` from https://lolwatcher.com and run it.
2. The installer is not code signed, so Windows shows "Windows protected your PC". Choose **More info**, then
   **Run anyway**. You can compare the SHA-256 checksum shown on the website and in the GitHub release first.
3. Pick a folder (no administrator rights needed) and install.

Uninstall through Windows Settings, Apps. That also removes the app's cache.

## How it works

The League client has a local interface (the "LCU API") that its own user interface uses to talk to the
client core. It is only reachable on your own PC at `https://127.0.0.1:<port>`. The port and a password that
changes on every client start are in the file `lockfile` in the League folder.

From the start the app asks the client for its phase twice a second:

- **Ready check:** with the Watcher switched on, it sends "accept", the same as clicking the button. With it
  off, it waits for your tap on the phone (or your click in the client).
- **Champ select:** it reads your champion for the display. It changes nothing on its own.
- **Loading screen and game:** it stops every request to the client. It then only reads the names in the
  Windows process list every two seconds until `League of Legends.exe` has ended.

A lock-in or ban from the phone only counts once the client itself reports it, and every tap names the turn
it was meant for, so a late tap cannot land on the next turn.

With **Phone** switched on, the app also runs a small web server in your home network (port 47823). The phone
talks only to that server, never to the League client. The QR code in the window carries a random key that is
new on every start of the app. Without it nobody in the network can trigger anything.

## What the app connects to

- `127.0.0.1`: your own League client.
- Riot's public Data Dragon server: champion, spell and rune names (cached per language in
  `%LOCALAPPDATA%\League Watcher`). The phone loads the pictures from there directly.
- `https://lolwatcher.com/version.json`: at start and then every six hours, never during a game, to notice a
  new version. The request carries nothing about you or the app, no identifier and no version number. A newer
  version shows as one line in the window. The app never downloads or installs anything by itself.

There is no account, no server of ours in between, no telemetry.

Other things the app deliberately does not do: it does not touch the running game, does not change game
files and does not read memory. The only action it takes on its own is accepting the match, and only with the
Watcher switched on. Everything else
happens only when you tap it on the phone, and only what a click in the client could do as well.

This is not an official Riot tool. The app is still in development. It has been submitted to Riot Games for
review in the Developer Portal; that review is not finished and Riot has not approved the app. Use it at your
own risk.

## Build from source

Windows, Python 3.12 (pywebview and pythonnet do not support 3.14 yet) and Inno Setup 6.7 or newer.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt -c constraints.txt
winget install --id JRSoftware.InnoSetup --scope user
.\build.ps1
```

The result is `dist\League-Watcher-Setup-<version>.exe`. The version comes from `VERSION` in `watcher.py`.

Run from source without building: `.venv\Scripts\pythonw.exe app.pyw`

### Try the phone page without League

```powershell
.venv\Scripts\python.exe tools\phone_demo.py
```

Then open `http://127.0.0.1:47823/#k=demo` in a browser (phone size through the developer tools). Add `aram`
to the command for ARAM with the bench. This simulated client is only reachable on your own PC and never
talks to the real one.

### Layout

| Path | Content |
|---|---|
| `app.pyw` | Starts the window and the watcher, shuts both down on close |
| `watcher.py` | The engine without a user interface (standard library only), holds `VERSION` |
| `phone.py` | Web server for the phone (key, live updates, commands to the engine) |
| `texts.py` | German and English texts of the engine and the phone server |
| `ui/` | The window (HTML, CSS, JS), `ui/phone/` is the phone page |
| `assets/` | App icon |
| `tools/` | Builds the icon and the installer artwork, collects the license texts for the installer, `phone_demo.py` simulates a League client |
| `build/` | PyInstaller spec, Inno Setup script, version resource, license texts that no package brings along |
| `build.ps1` | Builds everything up to the installer |

## Releases

Every release is built by GitHub Actions from the tagged commit of this repository
(`.github/workflows/release.yml`), so the installer can be traced back to the source shown here. The release
carries the installer and its SHA-256 checksum.

## Contributing

Bug reports and suggestions are welcome as issues. Development happens in a private working repository, and
this repository is exported from it once per release. Pull requests are therefore switched off. A change that
is taken over shows up with the next release.

## License

The source code is under the [MIT license](LICENSE). Third-party parts are listed in
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md); the two notification sounds are not under the MIT license,
see there. The installed app carries all license texts in its folder `licenses`.

League Watcher isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.

League Watcher was created under Riot Games' “Legal Jibber Jabber” policy using assets owned by Riot Games. Riot Games does not endorse or sponsor this project.
