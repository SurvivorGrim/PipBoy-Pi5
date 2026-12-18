<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/pipboy-pi5_logo.png" width="50%">

A wearable Fallout 4 style Pip-Boy 3000 Mk IV built around a Raspberry Pi 5 and a 3.5" screen: a working STAT /
INV / DATA / MAP / RADIO interface driven by real knobs, with a live street map of where you are, radio stations,
holotapes and live readouts from the Pi itself.

- [What's new since the 2024 build](#whats-new-since-the-2024-build)
- [Parts list](#parts-list)
- [Software setup (new build)](#software-setup-new-build)
- [Updating a PipBoy you already built](#updating-a-pipboy-you-already-built)
- [Optional tweaks: faster screen, cooler and longer battery life, faster start-up](#optional-tweaks)
- [Power](#power)
- [Using it](#using-it) · [Customising](#customising) · [Troubleshooting](#troubleshooting)
- [Assembly](#pipboy-assembly)

# Credits
The original source code from [ZapWizard](https://github.com/zapwizard/pypboy). Their project is insane, and you should check them out!

The original [Adafruit project by the Ruiz Brothers](https://learn.adafruit.com/raspberry-pi-pipboy-3000/overview) that I adapted for 2024.

The 3d Printer who got me the extra knob [3DPrintsByKai](https://www.instagram.com/3dprintsbykai), check out all their cool 3D prints!

# What's new since the 2024 build

**A real map**
- **MAP > WORLD MAP and LOCAL MAP** show a real street map of where you are, tinted Pip-Boy green. Your location
  comes from your internet connection (or set it yourself). The map is saved as you use it, so it keeps working
  offline for places you've already seen.
- Map icons for pubs, stations, churches, landmarks and towns around you, from OpenStreetMap.
- WORLD MAP starts zoomed out over your whole area; LOCAL MAP starts at street level. Turn the dial to zoom
  (turning it up zooms out).

**Radio and holotapes**
- Stations are always "on air": tuning in joins whatever that station is playing right now, part-way through the
  song, like a real broadcast. Nothing plays until you pick a station, and "Radio Off" really switches it off.
- Each station plays every song once per time round its playlist, then reshuffles, so the order is different
  every time it comes round (and never the same song twice in a row).
- A fine, live waveform of what's playing, on a bigger graph.
- **Holotapes**: INV > MISC, after the items (where Fallout 4 keeps them). Turn the dial onto a tape and you hear
  it go in, then it plays. Add your own.

**New pages**
- INV > **JUNK** and **MODS**; DATA > **WORKSHOPS**. Tabs and pages follow Fallout 4's order.
- Optional DATA > **SYSTEM** (the Pi's temperature, load, memory, storage, Wi-Fi and IP address), off by default:
  add `SHOW_SYSTEM = True` to `user_settings.py` and it appears after STATS.
- Equipped / playing markers (the small square) in the lists, like the game.

**A Pip-Boy that's alive**
- STAT > STATUS: RAD shows the Pi's CPU temperature; LEVEL counts the days since your Pip-Boy first started and the
  XP bar fills over each day.
- Vault Boy fidgets now and then, looks hurt when the battery is low (with a battery HAT), and looks irradiated
  when the Pi runs hot (75 °C and up, which a closed-up Pi 5 with passive heatsinks reaches - see [Power](#power)).
- Your condition is spelled out under the equipment boxes: MINOR, ADVANCED and CRITICAL RADIATION POISONING as
  the Pi heats past 75, 80 and 85 °C (at 80 °C it starts slowing itself down), or LOW HEALTH on a low battery.
  Nothing shows while you're healthy.
- The Pip-Boy's quiet background hum, a CRT-style screen (fine scan lines, darker corners), and colour themes
  (green, amber, blue, white or your own).
- The screen goes dark after 5 minutes without input (the radio keeps playing); any control wakes it.
- **Safe shutdown**: hold the encoder button for 3 seconds.

**Smoother and cooler on the 3.5" screen**
- The screen gets its picture over a slow serial (SPI) link. The PipBoy now only sends the part of the picture
  that changed, and matches its frame rate to what the screen can actually show (it times the link when it
  starts). That's much smoother and uses far less CPU, so the Pi runs cooler and the battery lasts longer.
- Optional: run the screen link at 20 MHz instead of 16 for about 60% more speed ([below](#faster-screen-20-mhz)).

**Controls and installing**
- The knobs work without a virtual keyboard or `sudo`, and the tab knob lands on every position reliably (it no
  longer skips RADIO when you turn to it).
- One command installs **and** updates. Updates keep your radio music, holotapes, settings and saved station, and
  your own settings live in `user_settings.py`, which updates never touch.

Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.

# Parts List

- [Raspberry Pi-5](https://www.raspberrypi.com/products/raspberry-pi-5/)
- [Pi-5 Heatsinks](https://category.yahboom.net/products/pi5-heatsink)
- [3.5 Inch 480x320 TFT Resistive Touchscreen](https://www.sunfounder.com/products/3-5-inch-touchscreen)
- [PipBoy Housing Printed](https://www.etsy.com/listing/1716535063/functional-3000-mkiv-for-use-with-a)
- [PipBoy Housing 3D Models](https://www.thingiverse.com/thing:1313387)
- [Extra 3D Knob](https://www.etsy.com/shop/3dprintsbykai)
- [Anker PowerCore 5,000mAh Portable Charger](https://www.amazon.com/Anker-PowerCore-Ultra-Compact-High-Speed-Technology/dp/B01CU1EC6Y) (see [Power](#power))
- [USB Mini Speaker Computer Speaker](https://www.walmart.com/ip/HONKYOB-USB-Mini-Speaker-Computer-Speaker-Powered-Stereo-Multimedia-Speaker-for-Notebook-Laptop-PC-Black/182421233)
- [Rotary Encoder Knob](https://www.adafruit.com/product/377)
- [Rotary Switch - 10 Position](https://www.sparkfun.com/products/13253) (the first 5 positions are used)
- [Neodymium Disc Magnets](https://www.kjmagnetics.com/proddetail.asp?prod=D42-N52)
- [Female to Female Header Jumper Wire](https://www.amazon.com/Solderless-Multicolored-Electronic-Breadboard-Protoboard/dp/B09FP2QC95/ref=sr_1_2)
- [Super Bright LED](https://www.adafruit.com/product/2700)
- [USB 2.0 Cable Male To Male Angle](https://www.ebay.com/itm/225873817359?chn=ps&mkevt=1&mkcid=28&var=524965204247&srsltid=AfmBOopzlNYnD836KYvnsTjsLpLBUJnghjdXJmBqm5temdgq9WCXy-A1ZVQ)
- [165.1-mm Silver Cabinet Latch](https://www.lowes.com/pd/Gatehouse-2-Pack-Zinc-Plated-Silver-Touch-Catch/1000390351)
- [3/4-in H Silver Mortise Interior Door Hinge](https://www.lowes.com/pd/Gatehouse-3-4-in-Satin-Nickel-Mortise-Door-Hinge-4-Pack/50056451)
- [Brown Faux Leather Fabric](https://www.joann.com/brown-faux-leather-fabric/19451053.html)
- [6mm Foam Padding](https://www.joann.com/pop-6mm-extra-thick-foam-sheet-9x12/16281487.html)
- [Velcro 15lb Gray](https://www.joann.com/velcro-brand-extreme-outdoor-strips-1inx4in-10-pkg-titanium/16704181.html)
- [#4-40 3/8 machine screws](https://www.homedepot.com/p/Everbilt-4-40-x-3-8-in-Phillips-Slotted-Round-Head-Machine-Screws-10-Pack-831431/317478830)

Optional: a small 5 V fan or the official Raspberry Pi 5 Active Cooler, if it fits your housing (see [Power](#power)).

# Software setup (new build)
You need a computer on the same network as the Pi, an Ethernet cable (or Wi-Fi), and a microSD card.
Commands in grey boxes are typed into the Pi over SSH - copy and paste them one box at a time.

### 1. Put the system on the SD card
1. Download the screen-ready system image
   [MPI3501-3.5inch--2023-12-05-raspios-bookworm-armhf](https://mega.nz/folder/ixQiTa7R#EM2uFGwMC8QSU6D4untoGA)
   (Raspberry Pi OS with the 3.5" screen driver).
2. Open [Raspberry Pi Imager](https://www.raspberrypi.com/software/), choose **Raspberry Pi 5**, then
   **Choose OS > Use Custom** and pick the downloaded file. Choose your SD card and write it.
3. Put the SD card in the Pi, attach the screen, plug in Ethernet, and power the Pi (a wall charger is best while
   setting up - see [Power](#power)).

### 2. Connect to the Pi
Give it a minute to boot, then from your computer:
```bash
ssh pi@raspberrypi.local
```
If that name isn't found, look up the Pi's IP address in your router's list of devices and use `ssh pi@<ip address>`.
The password on this image is `raspberry`. Change it to your own (and write it down):
```bash
passwd
```

### 3. Start to the desktop automatically
```bash
sudo raspi-config
```
Choose **System Options > Boot / Auto Login > Desktop Autologin**. Then choose **Advanced Options > Expand
Filesystem** - this image only uses about 7 GB of the card until you do, which isn't enough room for a system
update. Then **Finish** (say **No** if it offers to reboot).

### 4. Set up the screen
Open the Pi's boot settings:
```bash
sudo nano /boot/firmware/config.txt
```
Use the arrow keys to go to the **very bottom** of the file and paste these four lines:
```
dtoverlay=piscreen,speed=16000000,rotate=270
framebuffer_width=480
framebuffer_height=320
gpu_mem=2048
```
Save with **Ctrl+O**, **Enter**, then exit with **Ctrl+X**. (Only those four lines go in the file - not
`sudo reboot` or anything else.) If the image already has a `dtoverlay=piscreen` line, change that one instead of
adding a second.

The image also comes set up for the screen maker's own driver, which clashes with the lines above on a Pi 5 (two
drivers fight over the same screen) and adds a helper, `fbcp`, that doesn't work on a Pi 5 and holds up every
start by 7 seconds. Remove both:
```bash
sudo sed -i '/^dtoverlay=tft35a/d' /boot/firmware/config.txt
sudo sed -i -e '/^sleep 7$/d' -e '/^fbcp &$/d' /etc/rc.local
```

### 5. Hide desktop pop-ups
So no notifications appear over the PipBoy:
```bash
mkdir -p ~/.config/lxsession/LXDE-pi
echo "@lxpanel --profile LXDE-pi --plugin=networkmanager --hide" > ~/.config/lxsession/LXDE-pi/autostart
```

### 6. Install the PipBoy
```bash
curl -sSL https://raw.githubusercontent.com/SurvivorGrim/PipBoy-Pi5/main/install.sh | bash
```
It installs any system packages it needs (enter your password if asked) and downloads about 250 MB (the radio
music is included), so give it a few minutes. It puts the PipBoy in `/home/pi/PipBoy` and sets it to start
automatically. It ends with something like:
```
Done: 1318 added, 0 updated, 0 old files removed.
Now version 2.2.5. Restart the Pip-Boy (or reboot) to run it.
```

### 7. Set the volume and reboot
```bash
amixer -D pulse sset Master 90%
sudo reboot
```
After the boot animation the PipBoy starts by itself. Then have a look at the
[optional tweaks](#optional-tweaks) - they make it faster and cooler.

# Updating a PipBoy you already built
This works for a PipBoy set up with the 2024 instructions on this page (the code in `/home/pi/PipBoy`, starting at
login) and for every later update.

**What happens to your stuff:** your radio stations and music, holotapes, saved volume/station and map stay as they
are. If you changed `settings.py` (your inventory, stats, quests, map location...), those changes are moved into a
new file, `user_settings.py`, automatically. Nothing you edited yourself is overwritten or deleted - the installer
lists any such files at the end. Your old version is backed up first, so you can go back.

1. Power the PipBoy on (a wall charger is safest for updates) and make sure it's on your network.
2. From your computer, connect to it: `ssh pi@raspberrypi.local` (or `ssh pi@<ip address>`).
3. *(Optional)* see what would change, without changing anything:
   ```bash
   curl -sSL https://raw.githubusercontent.com/SurvivorGrim/PipBoy-Pi5/main/install.sh | bash -s -- --dry-run
   ```
4. Run the update:
   ```bash
   curl -sSL https://raw.githubusercontent.com/SurvivorGrim/PipBoy-Pi5/main/install.sh | bash
   ```
   It may install a few system packages first (enter your password if asked). At the end you'll see something like:
   ```
   Done: 38 added, 30 updated, 218 old files removed.
   Your previous version is saved in /home/pi/PipBoy.backup-20250101-120000
   Now version 2.2.5. Restart the Pip-Boy (or reboot) to run it.
   ```
   Lines starting with `kept` are files you had changed - they were left alone, which is fine.
5. Reboot: `sudo reboot`. The PipBoy starts by itself after the boot animation, as before.
6. Check it worked - after the boot animation, try:
   - Turn the tab knob through all five positions, both ways: every tab should come up, including **RADIO**.
   - **INV**, then click the encoder: you'll go through 7 pages (WEAPONS to AMMO). On **MISC**, turn the dial past
     the items onto a tape: you hear it being inserted, then it plays. Like the game there's no eject: it plays to
     the end, another tape replaces it, or the radio off/on key stops it.
   - **MAP**: a green street map of your area (it needs internet the first time). Click for **LOCAL MAP**, which
     starts at street level; turn the dial to zoom (up = out).
   - **RADIO**: nothing plays until you pick a station. Pick one - you join the song part-way through.
   - Hold the encoder button down for 3 seconds: a shutdown countdown appears. Turn the dial to cancel it.
7. Do the [optional tweaks](#optional-tweaks) if you haven't yet.

Running the command again later updates to the newest version; if nothing has changed it does nothing.

**Going back to your old version.** The backup has everything except the radio music (which the update never
touches). Replace `DATE` with the date shown in the update's output (`ls ~` lists the backups):
```bash
cd ~
mv PipBoy PipBoy-new
cp -a PipBoy.backup-DATE PipBoy
cp -an PipBoy-new/sounds/radio/. PipBoy/sounds/radio/
sudo reboot
```

# Optional tweaks
All of these are safe to run on a new or an existing build, and each can be undone.

### Faster screen (20 MHz)
The screen link runs at 16 MHz by default. 20 MHz makes the whole picture about 60% faster (tab changes, the
radio waveform, Vault Boy):
```bash
sudo sed -i 's/piscreen,speed=16000000/piscreen,speed=20000000/' /boot/firmware/config.txt
sudo reboot
```
- A few tiny green specks on the screen at 20 MHz are harmless (some people like the look). They're also what a
  nearly-empty battery looks like - see [Power](#power).
- If the picture is **garbled, segmented or frozen**, go back to 16 MHz:
  `sudo sed -i 's/piscreen,speed=20000000/piscreen,speed=16000000/' /boot/firmware/config.txt` and `sudo reboot`.
- Don't go higher: on a Pi 5 the next speed this link can run at is 25 MHz, which garbles this screen.

### Run cooler and longer on battery
The PipBoy is the only thing the Pi needs to run. This switches off things it doesn't use: Bluetooth, printing,
the modem manager, USB drive auto-mounting, the daily update checks and the desktop's window effects. SSH, Wi-Fi,
Ethernet, sound and the clock stay on.
```bash
for u in cups.service cups.socket cups.path cups-browsed.service ModemManager.service triggerhappy.service triggerhappy.socket udisks2.service apt-daily.timer apt-daily-upgrade.timer man-db.timer; do sudo systemctl disable --now $u 2>/dev/null; done
sudo systemctl mask --now bluetooth.service colord.service
mkdir -p ~/.config/autostart
printf '[Desktop Entry]\nType=Application\nName=xcompmgr\nHidden=true\n' > ~/.config/autostart/xcompmgr.desktop
sudo reboot
```
(Skip the Bluetooth part if you use Bluetooth speakers.) To undo:
```bash
sudo systemctl unmask bluetooth.service colord.service
for u in bluetooth.service cups.service cups.socket cups.path cups-browsed.service ModemManager.service triggerhappy.service triggerhappy.socket udisks2.service apt-daily.timer apt-daily-upgrade.timer man-db.timer; do sudo systemctl enable --now $u 2>/dev/null; done
rm ~/.config/autostart/xcompmgr.desktop
sudo reboot
```
With the daily update checks off, update the system yourself now and then if you like:
`sudo apt update && sudo apt full-upgrade` (on a wall charger). Afterwards, do the
[knob fix](#knobs-stop-working-after-a-system-update) (the update renames the Pi's GPIO pins) and the
[faster start-up](#faster-start-up) tweak (or the PipBoy takes an extra 90 seconds to appear after every start).

**Going further.** These switch off the rest of what the PipBoy doesn't use: the swap file (the Pi has far more
memory than it needs), the Bluetooth serial helper, remote desktop (VNC), the wait for the network at start-up
(the PipBoy doesn't wait for it anyway), disk checks for drive types the Pi doesn't use, the login console on the
serial port, the camera check, and two desktop pop-ups (the "switch to Wayland" and "change your password" prompts):
```bash
sudo dphys-swapfile swapoff; sudo dphys-swapfile uninstall
for u in dphys-swapfile.service hciuart.service wayvnc-control.service NetworkManager-wait-online.service e2scrub_reap.service e2scrub_all.timer nfs-client.target; do sudo systemctl disable $u 2>/dev/null; done
sudo systemctl mask serial-getty@ttyAMA0.service
for a in labwc-prompt pprompt; do printf '[Desktop Entry]\nType=Application\nName=%s\nHidden=true\n' $a > ~/.config/autostart/$a.desktop; done
sudo sed -i 's/^camera_auto_detect=1$/camera_auto_detect=0/' /boot/firmware/config.txt
sudo reboot
```
To undo:
```bash
sudo systemctl unmask serial-getty@ttyAMA0.service
for u in dphys-swapfile.service hciuart.service wayvnc-control.service NetworkManager-wait-online.service e2scrub_reap.service e2scrub_all.timer nfs-client.target; do sudo systemctl enable $u 2>/dev/null; done
rm ~/.config/autostart/labwc-prompt.desktop ~/.config/autostart/pprompt.desktop
sudo sed -i 's/^camera_auto_detect=0$/camera_auto_detect=1/' /boot/firmware/config.txt
sudo reboot
```

**Slower CPU, cooler Pi.** The PipBoy needs a small part of one CPU core, and its frame rate is set by the
screen link, not the CPU, so the Pi 5's full 2.4 GHz only makes heat. Capping it at 1.5 GHz lets it run at a lower
voltage: about 7-8 °C cooler and less drain on the battery, with no visible difference:
```bash
echo "arm_freq=1500" | sudo tee -a /boot/firmware/config.txt
sudo reboot
```
To undo: `sudo sed -i '/^arm_freq=1500$/d' /boot/firmware/config.txt` and `sudo reboot`.

### Faster start-up
After a system update (`apt full-upgrade`) the desktop waits 90 seconds at every start for a graphics device this
screen setup doesn't have, then carries on. This removes the wait. The updated file goes in `/etc`, which system
updates don't touch:
```bash
sudo cp /lib/systemd/system/lightdm.service /etc/systemd/system/lightdm.service
sudo sed -i -e 's/ dev-dri-card0.device dev-dri-renderD128.device//' -e '/^Wants=dev-dri-card0.device dev-dri-renderD128.device$/d' /etc/systemd/system/lightdm.service
sudo systemctl daemon-reload && sudo systemctl reenable lightdm
sudo reboot
```
To undo: `sudo rm /etc/systemd/system/lightdm.service && sudo systemctl daemon-reload && sudo systemctl reenable lightdm`.

If your PipBoy was built before these instructions covered it, also do the two clean-ups at the end of
[step 4](#4-set-up-the-screen), and before your first system update, run
`sudo raspi-config nonint do_expand_rootfs` and `sudo reboot` so there's room for it.

With all of the tweaks, a PipBoy goes from power-on to a running system in under 10 seconds.

### Wired only: switch Wi-Fi off
Only if your PipBoy always uses an Ethernet cable - with this it can't connect over Wi-Fi at all. Saves a little
battery:
```bash
echo "dtoverlay=disable-wifi" | sudo tee -a /boot/firmware/config.txt
sudo systemctl disable wpa_supplicant.service
sudo reboot
```
To undo: `sudo sed -i '/^dtoverlay=disable-wifi$/d' /boot/firmware/config.txt`,
`sudo systemctl enable wpa_supplicant.service` and `sudo reboot`.

# Power
The build runs from the **Anker PowerCore 5000**: 5 V at up to 2 A (10 W), 18.5 Wh. That's enough for the
PipBoy, with a few things worth knowing:

- **Battery life** is roughly 2-3 hours (an estimate - it depends on the radio, screen sleep and temperature).
  The [run cooler](#run-cooler-and-longer-on-battery) tweak and screen sleep stretch it.
- **A Pi 5 is designed for a 5 V / 5 A supply.** On a smaller one like this bank it works normally but limits
  its USB ports to 600 mA in total. The speaker and LED fit in that. Don't use the `usb_max_current_enable` or
  `PSU_MAX_CURRENT` settings some guides suggest to lift the limit - they're for strong, stable supplies and can
  overload a 2 A bank.
- **When the bank is nearly empty** its voltage sags before it cuts out. You'll see green specks or glitches on the
  screen, sound may drop out, and then the Pi turns off without shutting down. When the specks appear, hold the
  encoder button for 3 seconds to shut down safely and recharge. Check for power problems with
  `vcgencmd get_throttled` (`throttled=0x0` means all good; anything else means the power dipped or it overheated
  since boot).
- **For setup and updates** use a wall charger (a phone charger that gives 5 V at 2 A or more works) so a dying
  battery can't interrupt an install.
- **If you upgrade the bank**, pick one whose output gives 5 V at 3 A (many USB-C ones do) - more headroom, and
  more capacity means longer runs.
- **Heat:** with the faceplate on and passive heatsinks, a Pi 5 runs at about 75-80 °C even with the PipBoy's light
  load, and above 80 °C it starts slowing itself down. Vault Boy's irradiated face and the radiation poisoning line on STATUS are the PipBoy telling you so.
  The [run cooler](#run-cooler-and-longer-on-battery) tweak (especially the 1.5 GHz CPU cap) helps; a small fan
  helps most.
- The HP bar stays at its made-up value: a power bank can't report its charge to the Pi (a battery HAT can).

# Using it

### Controls
| Control | Keyboard | Does |
|---|---|---|
| Tab knob (10-position switch) | F1-F5 | STAT / INV / DATA / MAP / RADIO |
| Encoder click | 1-8 | next page in the current tab |
| Encoder turn | Up / Down | move through lists; zoom the map (up = out); play a holotape |
| Hold encoder 3 s | F10 | safe shutdown (3 s countdown - turn the dial to cancel) |
| | PgUp / PgDn | radio volume |
| | Insert | radio off / on; stop a holotape |
| | Esc | quit |

After 5 minutes without input the screen goes dark (the radio keeps playing); any control wakes it.

### Customising
Don't edit `settings.py` (updates replace it). Put your changes in `/home/pi/PipBoy/user_settings.py`
(`nano ~/PipBoy/user_settings.py`) - any setting from `settings.py` can go there, and updates never touch it.
For example:
```python
THEME = "amber"              # "green", "amber", "blue", "white", or your own (r, g, b)
SCREEN_SLEEP_MINUTES = 10    # 0 = never blank the screen
HUM_VOLUME = 0               # no background hum
MAP_LOCATION = (42.3601, -71.0589)   # pin the map instead of finding you from your internet connection
MAP_ZOOM = 16                # LOCAL MAP starting zoom (5-18, higher = closer)
MAP_DIAL_UP_ZOOMS_IN = True  # turn the dial up to zoom in instead of out
EQUIPPED = ["Laser Rifle", "Vault 111 Jumpsuit"]
SCANLINE_BAND = True         # bring back the sweeping glow band on the 3.5" screen (less smooth)
```
See `user_settings.example.py` for more. Restart the PipBoy (or reboot) after changing it.

**Your own holotapes:** make a folder in `~/PipBoy/holotapes/` and put `.ogg` files in it. Optionally add a
`holotape.xml` with `<data><metadata><title>My Tape</title><type>Audio</type></metadata></data>` for the title,
and a `<tape file="part1.ogg">My Tape, Part 1</tape>` line per file inside `<metadata>` to name each tape
(otherwise they're numbered). The included tapes use their in-game names; `HOLOTAPE_SPOUSE = "Nate"` in
`user_settings.py` makes "Hi Honey!" play Nate's recording instead of Nora's.
**Your own radio station:** a folder of `.ogg` files in `~/PipBoy/sounds/radio/`.

### Troubleshooting
- **Nothing shows after rebooting:** start it by hand over SSH to see the error message:
  `cd ~/PipBoy && DISPLAY=:0 python3 main.py` (Ctrl+C stops it).
- **Green specks, glitches or the Pi switching off on battery:** the bank is running out - see [Power](#power).
  On a wall charger, specks mean the 20 MHz screen speed is too fast for your screen: go back to 16 MHz.
- <a id="knobs-stop-working-after-a-system-update"></a>**Knobs stop working after a system update:** the
  newer kernel gives the Pi 5's GPIO pins a different device name, which the knob library doesn't look for. This
  adds the name it expects (a rule in `/etc`, which updates don't touch):
  ```bash
  echo 'SUBSYSTEM=="gpio", KERNEL=="gpiochip*", DRIVERS=="pinctrl-rp1", SYMLINK+="gpiochip4"' | sudo tee /etc/udev/rules.d/61-gpiochip4-rp1.rules
  sudo reboot
  ```
  To undo: `sudo rm /etc/udev/rules.d/61-gpiochip4-rp1.rules` and `sudo reboot`.
- **The PipBoy takes about 1½ minutes to appear after a system update:** do the
  [faster start-up](#faster-start-up) tweak.
- **A system update stops with "not enough space":** the card hasn't been expanded. Run
  `sudo raspi-config nonint do_expand_rootfs`, `sudo reboot`, then the update again.
- **No sound:** check the speaker is detected with `aplay -l` (it should list a USB device). If it isn't, reseat
  the USB plug and check the speaker cable's solder joints.
- **The map shows the old Commonwealth map:** the PipBoy hasn't been online yet. Once it is, it finds your
  location and downloads the map; places you've seen keep working offline. To pin the map somewhere, add
  `MAP_LOCATION = (latitude, longitude)` to `user_settings.py`.
- **No map icons:** they come from OpenStreetMap's free servers, which are sometimes busy. The PipBoy keeps
  retrying (hourly, then daily) and remembers them once it has them.
- **Holding the button doesn't turn the Pi off:** the countdown should still appear. Shutting down uses
  `sudo`, which the Pi's normal user can run without a password; if yours can't, set `SHUTDOWN_COMMAND` in
  `user_settings.py`.
- **Too loud / too quiet:** `amixer -D pulse sset Master 90%` sets the overall volume; PgUp/PgDn on a keyboard set
  the radio volume; `HUM_VOLUME` sets the background hum.

# PipBoy Assembly

1. **Speaker Disassembly**
    - Carefully open the speaker case. This may require breaking the plastic, so proceed with caution to avoid damaging the internal circuit and speaker components.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/001.jpg" width="20%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/002.jpg" width="30%">

2. **Raspberry Pi Preparation**
    - Attach heat sinks to the Raspberry Pi to ensure proper thermal management.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/Heatsinks.jpg" width="30%">

3. **Modifying the PipBoy Housing**
    - Remove the pegs and mounts from the inside of the PipBoy, ensuring to leave the four mounts designated for the Raspberry Pi intact.
    - Using a carving tool, create a square cutout as illustrated in the accompanying diagram to accommodate the encoder knob. Ensure that the drilled hole fits the knob securely.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/003.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/004.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/005.jpg" width="30%">

4. **Wiring Connections**
    - Separate the wires from the main strand.
    - Trim one end of the wires and strip them for soldering.
    - Solder the wires to the encoder switch as depicted in the reference image, then apply heat shrink tubing to prevent short circuits.
    - Repeat this process for the 10-point knob.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/006.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/007.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/008.jpg" width="30%">

5. **Audio USB Cable**
    - Cut the end off the USB cable connected to the audio circuit, noting the wire colors and soldering points.
    - For the angled USB cable, cut one end ensuring the correct angle faces right. Remove the shielding, strip the wires, and solder them according to the original color layout.
    - Make these joints solid and insulate each wire: a weak splice here is the usual reason the speaker stops being detected.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/009.jpg" width="20%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/011.jpg" width="30%">

6. **LED USB Cable**
    - Cut and strip another USB cable, removing the green and white wires while stripping the red and black.
    - Connect this USB cable to the LED, then apply heat shrink tubing as shown in the accompanying image.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/012.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/013.jpg" width="30%">

7. **10 Pin Knob Assembly**
    - Modify the bracket to accommodate the knob cables. A soldering iron can be used to carefully enlarge the holes. Place the knob in the enclosure and attach the 3D printed knob.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/015.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/016.jpg" width="30%">

8. **Mounting the Pi and Encoder Knob**
    - Mount the encoder knob. Trim the USB-C connector to fit through the designated hole. Plug the USB-C connector into the Raspberry Pi and secure it in place.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/014.jpg" width="30%">

9. **GPIO Pins**
    - Connect the female ends of both knobs to the GPIO pins as follows:

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/GPIO.jpg" width="60%">

10 Pin Knob Connections (one GPIO per tab):
```
- Pin 29 (Purple) - GPIO 5   STAT
- Pin 31 (Gray)   - GPIO 6   INV
- Pin 33 (Brown)  - GPIO 13  DATA
- Pin 35 (Red)    - GPIO 19  MAP
- Pin 37 (White)  - GPIO 26  RADIO
- Pin 39 (Black)  - GND
```

Encoder Knob Connections:
```
- Pin 30 (Blue)   - GND
- Pin 32 (Red)    - GPIO 12  (turn)
- Pin 34 (Orange) - GND
- Pin 36 (Yellow) - GPIO 16  (turn)
- Pin 38 (Green)  - GPIO 20  (click / hold to shut down)
```

10. **Securing Audio Circuitry**
    - Use super glue to attach the audio circuit and speakers, potentially removing foam from the back of the speakers for better fit.
    - Mount the LCD screen, consider using spacers or cardboard glued to the top of the I/O to ensure it sits flush, accounting for spacing of the female GPIO cable connections.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/021.jpg" width="30%">

11. **Face Plate Modifications**
    - Drill additional holes in the faceplate for screws and the second encoder switch.
    - Bend the pins on the second encoder switch and glue it to the underside of the faceplate, followed by attaching the 3D-printed knob.
    - Affix the LED light cover and screen cover to the faceplate.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/017.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/018.jpg" width="20%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/019.jpg" width="30%">

12. **Face Plate Assembly**
    - Connect the USB cables and run the LED into the faceplate, then secure the faceplate using machine screws. Glue the 10 pin knob enclosure to the side of the Pipboy housing.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/020.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/022.jpg" width="30%">

13. **Wrist Magnets Mounting**
    - Attach magnets to the designated mounting points on the wrist mounts, ensuring that opposite ends attract.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/023.jpg" width="30%">

14. **Padding Assembly**
    - Cut two foam pieces to fit inside the wrist mount. Fold and hot glue vinyl to the foam for added comfort, then secure the padding inside the wrist mounts.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/024.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/025.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/026.jpg" width="20%">

15. **Hinge and Latch Assembly**
    - Drill and screw hinges onto the back and attach the latch on the front, adjusting it as necessary and securing with super glue.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/027.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/028.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/029.jpg" width="30%">

16. **Power Tube Assembly**
    - Drill a 1in opening in the power tube cap to allow cables to run through. Glue the power tube mounts as indicated in the reference image and attach the power tube cap to the external battery pack.
    - Use a small piece of gray Velcro to the back of the PipBoy to enhance stability.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/030.jpg" width="30%"> <img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/031.jpg" width="30%">

17. **Power on!**
    - Finally, connect the USB to the power tube's connector. Note that this may be challenging; future builds may include an improved method. Read [Power](#power) for battery life and what a low battery looks like.

<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/032.jpg" width="50%">
