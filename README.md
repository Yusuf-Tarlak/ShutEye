# ShutEye

A small Windows tool that shuts down, restarts, sleeps or logs off your PC at the time you pick.

Shutdown and restart are scheduled through Windows' own `shutdown` command, so the timer keeps working even if you close the program. Sleep and log off can't be scheduled that way, so for those two the window needs to stay open.

## Features

- Pick any date and time, or use the quick buttons (+15 min, +30 min, +1 hour, +2 hours)
- Live countdown, cancel anytime
- Remembers the pending schedule if you close and reopen the app
- If some other app already scheduled a shutdown, ShutEye asks if you want to replace it
- Interface in 12 languages, selectable from the top right

## Running

Grab `ShutEye.exe` from the [Releases](../../releases) page, no install needed.

Or run it from source. Only needs Python 3.8+ with tkinter, no extra packages:

```
python shuteye.py
```

## Building the exe

```
pip install pyinstaller
pyinstaller --onefile --noconsole --name Shuteye --icon ikon.ico shuteye.py
```

## Notes

- Cancelling uses `shutdown /a`, so it also cancels shutdowns scheduled outside the app.
- Sleep uses `SetSuspendState`. If hibernation is enabled on your system Windows may hibernate instead, that's normal Windows behavior.

Türkçe: ShutEye, seçtiğin tarih ve saatte bilgisayarı kapatan küçük bir araç. Kapatma/yeniden başlatma Windows'un kendi zamanlayıcısına kurulduğu için programı kapatsan da çalışır. Dili sağ üstten değiştirebilirsin.

## License

MIT
