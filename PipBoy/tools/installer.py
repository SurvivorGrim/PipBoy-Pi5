#!/usr/bin/env python3
"""Install or update the Pip-Boy software. Normally run by install.sh; can also be run directly:

    python3 tools/installer.py NEW_PIPBOY_FOLDER INSTALL_FOLDER [--dry-run]

Fresh install (INSTALL_FOLDER missing/empty): copies everything and sets up auto-start.
Update (an existing PipBoy folder, e.g. one copied from the original 2024 README):
  - backs the old code up first (INSTALL_FOLDER.backup-DATE, radio music excluded - it's never deleted)
  - moves your changes from the old settings.py into user_settings.py (only the first time)
  - replaces program files; keeps your saved volume/station, user_settings.py, map cache and radio stations
  - only replaces or removes old files that are unchanged from the original release - anything you edited
    yourself is kept and listed at the end
Uses only the Python standard library.
"""
import ast
import hashlib
import json
import os
import shutil
import sys
import time
import warnings

HERE = os.path.dirname(os.path.abspath(__file__))

# Never touched by an update: your own files and runtime state
KEEP = ("saved.py", "user_settings.py", "maps/")
# Your content areas: new files are added, old default files updated, but nothing of yours is replaced or deleted
USER_CONTENT = ("sounds/radio/", "holotapes/")
# Left out of the backup (big, and never deleted by the installer)
NO_BACKUP = ("sounds/radio/", "maps/", "__pycache__")

AUTOSTART = os.path.expanduser("~/.config/autostart/pipboy.desktop")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def walk(root):
    """Relative paths of all regular files under root (skipping __pycache__, and special files such as the named
    pipe .lgd-nfy0 that the Pi's GPIO library leaves in the folder while the Pip-Boy is running)."""
    out = []
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x != "__pycache__"]
        for f in files:
            if os.path.isfile(os.path.join(d, f)):
                out.append(os.path.relpath(os.path.join(d, f), root).replace(os.sep, "/"))
    return sorted(out)


def starts(path, prefixes):
    return any(path == p or path.startswith(p) for p in prefixes)


class Installer(object):
    def __init__(self, src, dest, dry_run=False):
        self.src = os.path.abspath(src)
        self.dest = os.path.abspath(dest)
        self.dry = dry_run
        with open(os.path.join(HERE, "upstream_release.json")) as f:
            release = json.load(f)
        self.original_settings = release["settings"]  # name -> repr(default value) in the 2024 settings.py
        # path -> every sha256 that file has had in a release (2024 original, 2.0.0, ...): a file matching one of
        # them is unchanged by you, so it's safe to update or remove
        self.known = {path: {digest} for path, digest in release["files"].items()}
        try:
            with open(os.path.join(HERE, "releases.json")) as f:
                for path, digests in json.load(f)["files"].items():
                    self.known.setdefault(path, set()).update(digests)
        except (OSError, ValueError, KeyError):
            pass
        self.kept = []                                # (path, reason) left alone because you changed them
        self.done = {"added": 0, "updated": 0, "removed": 0}
        self.quiet = False

    def log(self, text):
        if not self.quiet:
            print(("[dry run] " if self.dry else "") + text)

    # ---- steps ----

    def run(self):
        if not os.path.isfile(os.path.join(self.src, "main.py")):
            sys.exit("Not a Pip-Boy folder: %s" % self.src)
        fresh = not os.path.isfile(os.path.join(self.dest, "main.py"))
        if fresh:
            self.log("Fresh install into %s" % self.dest)
        else:
            if self.up_to_date():
                self.log("The Pip-Boy in %s is already up to date (version %s)." % (self.dest, self.version(self.dest)))
                self.autostart()
                return
            self.log("Updating the Pip-Boy in %s (from version %s)" % (self.dest, self.version(self.dest)))
            self.backup()
            self.migrate_settings()
        self.copy_files()
        if not fresh:
            self.remove_obsolete()
        self.autostart()
        self.report(fresh)

    def up_to_date(self):
        """True if an update would change nothing (so no backup is needed)."""
        probe = Installer(self.src, self.dest, dry_run=True)
        probe.quiet = True
        probe.copy_files()
        probe.remove_obsolete()
        return not any(probe.done.values())

    @staticmethod
    def version(folder):
        try:
            with open(os.path.join(folder, "VERSION")) as f:
                return f.read().strip()
        except OSError:
            return "2024 original"

    def backup(self):
        """Copy the current install (minus radio music and map cache) next to it."""
        target = "%s.backup-%s" % (self.dest, time.strftime("%Y%m%d-%H%M%S"))
        self.backup_dir = target
        self.log("Backing up to %s" % target)
        if self.dry:
            return
        for rel in walk(self.dest):
            if starts(rel, NO_BACKUP) and not rel.endswith("station.ini"):
                continue
            out = os.path.join(target, rel)
            os.makedirs(os.path.dirname(out), exist_ok=True)
            shutil.copy2(os.path.join(self.dest, rel), out)

    def migrate_settings(self):
        """First update only: copy the values you changed in the old settings.py into user_settings.py."""
        old_path = os.path.join(self.dest, "settings.py")
        user_path = os.path.join(self.dest, "user_settings.py")
        if os.path.exists(user_path) or not os.path.exists(old_path):
            return
        if self.version(self.dest) != "2024 original":
            return      # already on the new layout; its settings.py held no personal changes
        old = literal_settings(old_path)
        new_names = set(literal_settings(os.path.join(self.src, "settings.py"))) | {"MAP_LOCATION"}
        lines = []
        for name, value in sorted(old.items()):
            if repr(value) == self.original_settings.get(name):
                continue                    # unchanged from the original release
            if name == "MAP_FOCUS":
                # Old setting was (longitude, latitude); the new map takes (latitude, longitude)
                lines.append("MAP_LOCATION = %r   # from your old MAP_FOCUS" % ((value[1], value[0]),))
            elif name in new_names:
                lines.append("%s = %r" % (name, value))
        if not lines:
            return
        self.log("Moving %d personal setting(s) from settings.py into user_settings.py" % len(lines))
        if not self.dry:
            with open(user_path, "w") as f:
                f.write('"""Your personal settings (moved here from your old settings.py by the installer).\n'
                        'Anything set here overrides settings.py; updates never change this file."""\n\n')
                f.write("\n".join(lines) + "\n")

    def copy_files(self):
        for rel in walk(self.src):
            if starts(rel, KEEP):
                if not os.path.exists(os.path.join(self.dest, rel)):
                    self.put(rel, "added")          # e.g. a first saved.py
                continue
            target = os.path.join(self.dest, rel)
            if not os.path.exists(target):
                self.put(rel, "added")
                continue
            current = sha256(target)
            if current == sha256(os.path.join(self.src, rel)):
                continue                            # already up to date
            if self.changed_by_user(rel, current):
                self.kept.append((rel, "you changed it - kept yours; the new version wasn't installed"))
                continue
            self.put(rel, "updated")

    def changed_by_user(self, rel, current_hash):
        """True for a file you edited yourself (content/radio/assets). Program files (and the release
        fingerprints) are always replaced - the old version is in the backup."""
        if rel == "tools/releases.json" or (rel.endswith(".py") and not starts(rel, USER_CONTENT)):
            return False
        return current_hash not in self.known.get(rel, ())

    def remove_obsolete(self):
        """Delete files from earlier releases that this version no longer uses - unless you changed them."""
        for rel, digests in sorted(self.known.items()):
            target = os.path.join(self.dest, rel)
            if os.path.exists(os.path.join(self.src, rel)) or not os.path.exists(target):
                continue
            if starts(rel, KEEP) or starts(rel, USER_CONTENT):
                continue
            if sha256(target) not in digests:
                self.kept.append((rel, "no longer used, but you changed it - left in place"))
                continue
            self.done["removed"] += 1
            if not self.dry:
                os.remove(target)
        if not self.dry:
            # Tidy away now-empty folders and stale compiled files
            for d, dirs, files in os.walk(self.dest, topdown=False):
                if os.path.basename(d) == "__pycache__":
                    shutil.rmtree(d, ignore_errors=True)
                elif d != self.dest and not os.listdir(d):
                    os.rmdir(d)

    def put(self, rel, kind):
        self.done[kind] += 1
        if self.dry:
            return
        target = os.path.join(self.dest, rel)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copy2(os.path.join(self.src, rel), target + ".new")
        os.replace(target + ".new", target)     # never leave a half-copied file

    def autostart(self):
        """Start the Pip-Boy at login (the same desktop entry the original README used)."""
        entry = ("[Desktop Entry]\nName=PipBoy\nComment=Run PipBoy Python Script\n"
                 "Exec=sh -c 'cd %s && python3 main.py'\nIcon=python\nTerminal=false\nType=Application\n" % self.dest)
        if os.path.exists(AUTOSTART):
            with open(AUTOSTART) as f:
                if self.dest in f.read():
                    return
            self.log("Note: %s starts something else - left as it is." % AUTOSTART)
            return
        self.log("Adding auto-start at login: %s" % AUTOSTART)
        if not self.dry:
            os.makedirs(os.path.dirname(AUTOSTART), exist_ok=True)
            with open(AUTOSTART, "w") as f:
                f.write(entry)
            os.chmod(AUTOSTART, 0o755)

    def report(self, fresh):
        d = self.done
        self.log("Done: %d added, %d updated, %d old files removed." % (d["added"], d["updated"], d["removed"]))
        for rel, why in self.kept:
            self.log("  kept %s (%s)" % (rel, why))
        if not fresh:
            self.log("Your previous version is saved in %s" % self.backup_dir)
        self.log("Now version %s. Restart the Pip-Boy (or reboot) to run it." % self.version(self.src))
        if fresh and os.path.exists("/boot/firmware/config.txt"):
            with open("/boot/firmware/config.txt") as f:
                if "piscreen" not in f.read():
                    self.log("Screen: add the 3.5\" screen lines to /boot/firmware/config.txt (see README).")


def literal_settings(path):
    """name -> value for every plain `NAME = <literal>` line in a settings file (nothing is executed)."""
    values = {}
    with open(path) as f, warnings.catch_warnings():
        warnings.simplefilter("ignore")         # e.g. old "images\inventory" strings
        try:
            tree = ast.parse(f.read())
        except SyntaxError as err:
            print("Couldn't read %s (%s) - your old settings weren't moved; it's in the backup." % (path, err))
            return {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            try:
                values[node.targets[0].id] = ast.literal_eval(node.value)
            except ValueError:
                pass
    return values


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if len(args) != 2:
        sys.exit(__doc__)
    Installer(args[0], args[1], dry_run="--dry-run" in sys.argv).run()
