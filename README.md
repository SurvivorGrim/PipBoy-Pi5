<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/pipboy-pi5_logo.png" width="50%">

# Credits
The original source code from [ZapWizard](https://github.com/zapwizard/pypboy). Their project is insane, and you should check them out!

The original [Adafruit project by the Ruiz Brothers](https://learn.adafruit.com/raspberry-pi-pipboy-3000/overview) that I adapted for 2024.

The 3d Printer who got me the extra knob [3DPrintsByKai](https://www.instagram.com/3dprintsbykai), check out all their cool 3D prints! 

# Parts List

- [Raspberry Pi-5](https://www.raspberrypi.com/products/raspberry-pi-5/)
- [Pi-5 Heatsinks](https://category.yahboom.net/products/pi5-heatsink)
- [3.5 Inch 480x320 TFT Resistive Touchscreen](https://www.sunfounder.com/products/3-5-inch-touchscreen)
- [PipBoy Housing Printed](https://www.etsy.com/listing/1716535063/functional-3000-mkiv-for-use-with-a)
- [PipBoy Housing 3D Models](https://www.thingiverse.com/thing:1313387)
- [Extra 3D Knob](https://www.etsy.com/shop/3dprintsbykai)
- [Anker PowerCore 5,000mAh Portable Charger](https://www.amazon.com/Anker-PowerCore-Ultra-Compact-High-Speed-Technology/dp/B01CU1EC6Y)
- [USB Mini Speaker Computer Speaker](https://www.walmart.com/ip/HONKYOB-USB-Mini-Speaker-Computer-Speaker-Powered-Stereo-Multimedia-Speaker-for-Notebook-Laptop-PC-Black/182421233)
- [Rotary Encoder Knob](https://www.adafruit.com/product/377)
- [Rotary Switch - 10 Position](https://www.sparkfun.com/products/13253)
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

# Raspberry Pi Setup

## Initial Setup
- Use Raspberry Pi Imager to burn [MPI3501-3.5inch--2023-12-05-raspios-bookworm-armhf](https://mega.nz/folder/ixQiTa7R#EM2uFGwMC8QSU6D4untoGA) to an SD card.
- Insert the SD card into the Pi.
- Plug in Ethernet.
- Attach the screen.
- Plug the Pi into the external charger to boot.


## Setup Pi
SSH into the Pi:

```bash
ssh pi@<pi_ip_address>

sudo raspi-config
```

Update and set the boot to desktop GUI:
- Update
- System Options > Boot / Auto Login > B4 Desktop AutoLogin Desktop GUI
- Finish


Edit `config.txt`:

```bash
sudo nano /boot/firmware/config.txt
```

Add the following lines:

```bash
dtoverlay=piscreen,speed=16000000,rotate=270
framebuffer_width=480
framebuffer_height=320
gpu_mem=2048
```

Reboot the Pi:

```bash
sudo reboot
```

## Install or Update the PipBoy Software

> **PipBoy 2.1 is a major update.** New pages (JUNK, MODS, HOLOTAPES, WORKSHOPS, WORLD/LOCAL MAP), a real map of
> where you are, an always-on-air radio, holotapes, colour themes, a CRT screen look, screen sleep, a safe-shutdown
> button and much more - see [What's new](#whats-new-in-21). It also installs differently: one command now installs
> **and** updates, and an update keeps your music, settings and changes.

The same command does a fresh install or an update. It needs the Pi to be online, and downloads about 250 MB
(the radio music is included), so give it a few minutes.

### Updating a PipBoy you already built
This is for a PipBoy set up with the earlier instructions on this page (the code in `/home/pi/PipBoy`, starting
at login) - and for later updates too.

**What happens to your stuff:** your radio stations and music, holotapes, saved volume/station and map stay as
they are. If you changed `settings.py` (your inventory, stats, quests, map location...), those changes are moved into a new file,
`user_settings.py`, automatically. Nothing you edited yourself is overwritten or deleted - the installer lists any
such files at the end. Your old version is backed up first, so you can go back.

1. Power the PipBoy on and make sure it's on your network (Wi-Fi or Ethernet).
2. From your computer, connect to it: `ssh pi@<pi_ip_address>`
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
   Now version 2.1.0. Restart the Pip-Boy (or reboot) to run it.
   ```
   Lines starting with `kept` are files you had changed - they were left alone, which is fine.
5. Reboot: `sudo reboot`. The PipBoy starts by itself after the boot animation, as before.
6. Check it worked - after the boot animation, try:
   - **INV** (knob position 2), then click the encoder: you'll go through 8 pages, ending with **HOLOTAPES**.
     Turn the dial onto a tape: you hear it being inserted, then it plays. Turn back to **Eject** to stop it.
   - **MAP**: a green street map of your area (it needs internet the first time; the location comes from your
     internet connection). Click for **LOCAL MAP**; turn the dial to zoom.
   - **RADIO**: nothing plays until you pick a station. Pick one - you join the song part-way through, like a real
     broadcast.
   - **STAT** footer: `LEVEL 1` - it goes up by one every day.
   - Hold the encoder button down for 3 seconds: a shutdown countdown appears. Turn the dial to cancel it, or let it
     count down and the Pi shuts down safely.

Running the command again later updates to the newest version; if nothing has changed it does nothing.

### Fresh install
Do the [Raspberry Pi Setup](#raspberry-pi-setup) steps above, then steps 2, 4 and 5 from the update instructions.
It puts the PipBoy in `/home/pi/PipBoy` and sets it to start at login (the "Make a Shortcut" step of the old
instructions is no longer needed). To install somewhere else, add `-s -- --dir /path/to/folder` after `bash`.

### Going back to your old version
The backup has everything except the radio music (which the update never touches). Replace `DATE` with the date
shown in the update's output (`ls ~` lists the backups):
```bash
cd ~
mv PipBoy PipBoy-2.1
cp -a PipBoy.backup-DATE PipBoy
cp -an PipBoy-2.1/sounds/radio/. PipBoy/sounds/radio/
sudo reboot
```

### Troubleshooting
- **Nothing shows after rebooting:** start it by hand over SSH to see the error message:
  `cd ~/PipBoy && DISPLAY=:0 python3 main.py` (Ctrl+C stops it).
- **The map shows the old Commonwealth map:** the PipBoy hasn't been online yet. Once it is, it finds your
  location and downloads the map; places you've seen keep working offline. To pin the map somewhere, add
  `MAP_LOCATION = (latitude, longitude)` to `user_settings.py`.
- **No map icons:** they come from OpenStreetMap's free servers, which are sometimes busy. The PipBoy keeps
  retrying (hourly, then daily) and remembers them once it has them.
- **Holding the button doesn't turn the Pi off:** the countdown should still appear. Shutting down uses
  `sudo shutdown`, which the Pi's normal user can run without a password; if yours can't, set
  `SHUTDOWN_COMMAND` in `user_settings.py`.
- **Too loud / too quiet:** PgUp/PgDn on a keyboard set the radio volume; `HUM_VOLUME` sets the background hum.

### Customising
Don't edit `settings.py` (updates replace it). Put your changes in `/home/pi/PipBoy/user_settings.py`
(`nano ~/PipBoy/user_settings.py`) - any setting from `settings.py` can go there, and updates never touch it.
For example:
```python
THEME = "amber"              # "green", "amber", "blue", "white", or your own (r, g, b)
SCREEN_SLEEP_MINUTES = 10    # 0 = never blank the screen
HUM_VOLUME = 0               # no background hum
MAP_LOCATION = (42.3601, -71.0589)
EQUIPPED = ["Laser Rifle", "Vault 111 Jumpsuit"]
```
See `user_settings.example.py` for more. Restart the PipBoy (or reboot) after changing it.

**Your own holotapes:** make a folder in `~/PipBoy/holotapes/` and put `.ogg` files in it. Optionally add a
`holotape.xml` with `<data><metadata><title>My Tape</title><type>Audio</type></metadata></data>` for the title.
**Your own radio station:** a folder of `.ogg` files in `~/PipBoy/sounds/radio/`.

### Controls
| Control | Keyboard | Does |
|---|---|---|
| 10-position knob | F1-F5 | STAT / INV / DATA / MAP / RADIO |
| Encoder click | 1-8 | next page in the current tab |
| Encoder turn | Up / Down | move through lists; zoom the map; play a holotape |
| Hold encoder 3 s | F10 | safe shutdown (3 s countdown - turn the dial to cancel) |
| | PgUp / PgDn | radio volume |
| | Insert | radio off / on; eject a holotape |
| | Esc | quit |

After 5 minutes without input the screen goes dark (the radio keeps playing); any control wakes it.

### What's new in 2.1
- **New pages**: INV > JUNK, MODS and HOLOTAPES; DATA > WORKSHOPS; MAP > WORLD MAP and LOCAL MAP.
- **Holotapes** are back: turn the dial onto a tape to insert and play it; the radio comes back on when it ends.
  Add your own in `holotapes/`.
- **Map icons**: pubs, stations, churches, landmarks and towns around you, from OpenStreetMap.
- **Equipped / playing markers** (the small square) in the lists, like the game.
- **Colour themes**: amber, blue, white or your own colour (`THEME`).
- **CRT look**: a faint flicker and darker corners (`CRT_EFFECTS`), and the Pip-Boy's quiet hum (`HUM_VOLUME`).
- **Radio display**: a fine, live waveform of what's playing, on a bigger graph.
- **STAT footer**: LEVEL counts the days since your Pip-Boy first started; the XP bar fills over each day.
  Vault Boy looks irradiated when the Pi runs hot, hurt when the battery is low, and fidgets now and then.
- **Screen sleep** after 5 minutes without input (`SCREEN_SLEEP_MINUTES`).
- **Safe shutdown**: hold the encoder button for 3 seconds (`SHUTDOWN_COMMAND`).
- The page names are evenly spaced on every tab.

### What was new in 2.0
(2.0 was never released on its own - all of this comes with 2.1.)
- Smoother: aims for 60 fps (was 32), with much less CPU use.
- **Map**: a real street map around you (location from your internet connection, or set `MAP_LOCATION`), tinted
  Pip-Boy green and cached for offline use.
- **Radio**: stations are always "on air" - tuning in plays whatever that station is broadcasting right now.
  Nothing plays until you pick a station. "Radio Off" really switches it off.
- **DATA > SYSTEM**: live temperature, load, memory, storage, Wi-Fi and IP address of the Pi.
  STAT > STATUS shows the CPU temperature as RAD (and battery level as HP if you have a battery HAT).
- The knobs no longer need a virtual keyboard or `sudo`.
- A one-command installer/updater that keeps your settings and music.

Map data © [OpenStreetMap](https://www.openstreetmap.org/copyright) contributors.

## Turn Off Notifications
Create the necessary directory and update autostart:

```bash
mkdir -p /home/pi/.config/lxsession/LXDE-pi
nano /home/pi/.config/lxsession/LXDE-pi/autostart
```

Add the following line:

```bash
@lxpanel --profile LXDE-pi --plugin=networkmanager --hide
```

## Turn Off Auto Updates
Edit the `99-disable-updates` configuration:

```bash
sudo nano /etc/apt/apt.conf.d/99-disable-updates
```

Add the following lines:

```bash
APT::Periodic::Update-Package-Lists "0";
APT::Periodic::Download-Upgradeable-Packages "0";
APT::Periodic::AutocleanInterval "0";
APT::Periodic::Unattended-Upgrade "0";
```

## Set Volume
Set the volume to 90%:

```bash
amixer -D pulse sset Master 90%
```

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

10 Pin Knob Connections:
```bash
- Pin 29 (Purple) - GPIO 5
- Pin 31 (Gray) - GPIO 6
- Pin 33 (Brown) - GPIO 13
- Pin 35 (Red) - GPIO 19
- Pin 37 (White) - GPIO 26
- Pin 39 (Black) - GND
```

Encoder Knob Connections:
```bash
- Pin 30 (Blue) - GND
- Pin 32 (Red) - GPIO 12
- Pin 34 (Orange) - GND
- Pin 36 (Yellow) - GPIO 16
- Pin 38 (Green) - GPIO 20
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
    - Finally, connect the USB to the power tube's connector. Note that this may be challenging; future builds may include an improved method. The external battery pack utilized here is recommended for managing the overall amp draw without glitches.
   
<img src="https://github.com/SurvivorGrim/PipBoy-Pi5/blob/main/images/032.jpg" width="50%">
