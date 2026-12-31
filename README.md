<img width="1344" height="756" alt="TOTFZ NEW5 LogoRemoved" src="https://github.com/user-attachments/assets/d5580865-c112-436f-bb28-90fa86eb2513" />



# [T.O.T.F.Z.] — Tales of The Forgotten Zone (The Radioactive Bin)
### Official WORK IN PROGRESS Wabbajack Installation Guide -- This guide is subject to changes as progress is made on the collection.

---

## 📌 Overview

Welcome to the **[T.O.T.F.Z.] — Tales of The Forgotten Zone (The Radioactive Bin)** installation guide for **S.T.A.L.K.E.R. 2: Heart of Chornobyl**.

**[T.O.T.F.Z.]** is a custom **Wabbajack Mod List** powered by **Mod Organizer 2 (MO2)** and custom MO2 plugins made by XirlioMerazul, which provide not only an easier installation of certain problematic mods and mod compatibility management, but also proper load order assigning (not just the left panel, but the actual pak mod files themselves). 

It expands survival mechanics, A-Life encounters, anomalies, gear, and atmosphere across the Zone while keeping everything neatly organized inside a self-contained MO2 portable instance.

This collection is an absurdly massive WIP overhaul of S.T.A.L.K.E.R. 2 : Shadow of Chornobyl, using major overhaul mods such as OXA , Better Ballistics Redux - Hardcore Zone Overhaul , Project Itemization Reborn , Stalker Unlimited - Overhaul and Expansion , Redacted Zone and others, to provide a better and more interesting experience.

> ⚠️ **Current Status:** `v0.0.3 -WIP-` (Early Work-in-Progress build — testing & feedback welcome and required).

---

## ⚙️ System Requirements & Storage

* **Operating System:** Windows 10 / 11 (64-bit)
* **Base Game & DLC Required:** Official **Steam** installation of **S.T.A.L.K.E.R. 2: Heart of Chornobyl (v2.1.5)** + the **Cost of Hope** expansion DLC
* **Total Disk Space Required:** **~30 GB free space** on an SSD (ideally SSD NVMe M.2 , but a SATA 3 SSD should work as well, though it's noticeably slower)
  * **Download Archives (`downloads`):** ~13 GB 
  * **Installed Modlist (`mods` + MO2):** ~15 GB 
  * *(Tip: Once installation finishes, you can keep the `downloads` folder to make future list updates faster, or delete it to free up ~12.6 GB). Note that storage requirements may change in the future as the collection is receiving updates.*

**TARGET DESKTOP HARDWARE**:
- GPU RTX4070 12GB
- CPU Intel i7-13700F
- RAM 32GB DDR5 4400Mhz
  
**This is what the collection is built and optimized for**, that doesn't mean you can't try, let me know how it goes and what hardware you have.
---

## 🛠️ Required Software & Game Ownership

Before installing **[T.O.T.F.Z.]**, ensure your PC has these prerequisites installed:

### 1. Microsoft Visual C++ & .NET Runtimes
* [Microsoft Visual C++ Redistributable (x64)](https://aka.ms)
* [Latest .NET Desktop Runtime](https://microsoft.com)

### 2. Clean Steam Copy of S.T.A.L.K.E.R. 2 (v2.1.5) + Cost of Hope DLC
* Must be a legitimate **Steam** copy of **S.T.A.L.K.E.R. 2: Heart of Chornobyl** updated to **v2.1.5** with the **Cost of Hope** expansion owned and installed (verify under **Steam -> Properties -> DLC** that **Cost of Hope** is checked and downloaded).
* **Disable Automatic Steam Updates** so future patches don't break your modded playthrough:
  1. Open **Steam** -> right-click **S.T.A.L.K.E.R. 2: Heart of Chornobyl** -> **Properties**.
  2. Go to **Updates** -> set **Automatic Updates** to **"Wait until I launch the game"**.

---

## 🧹 Step 1 — Clean Your Vanilla Game Directory (Mandatory)

**[T.O.T.F.Z.]** requires a completely clean, unmodded vanilla game directory. Leftover files from Steam Workshop, Vortex, or manual installs will load outside MO2 and cause crashes.

1. **Remove Steam Workshop Mods:**
   * Open Steam -> **S.T.A.L.K.E.R. 2 -> Workshop -> Your Files -> Subscribed Items** -> unsubscribe from everything.
   * Confirm `<SteamLibrary>\steamapps\workshop\content\1643320\` is empty.
2. **Purge Vortex Mods (if ever used):**
   * Open Vortex -> select S.T.A.L.K.E.R. 2 -> click **Purge Mods**, then close Vortex.
3. **Clear Manual Mods in Vanilla Folders:**
   * Open `...\SteamLibrary\steamapps\common\S.T.A.L.K.E.R. 2 Heart of Chornobyl\Stalker2\Content\Paks\~mods\` and delete any `.pak`, `.utoc`, `.ucas`, or subfolders inside it.
   * Open `...\Stalker2\Binaries\Win64\` and remove any old manually added `.asi`, `UE4SS`, or proxy `.dll` files (`winmm.dll`, `dsound.dll`, `dwmapi.dll`).
4. **Clear Old AppData Configs & Shader Cache:**
   * Press **`Win + R`**, type `%localappdata%\Stalker2\Saved\`, and press **Enter**.
   * Delete any leftover `Engine.ini` inside `Config\Windows\` and delete `Stalker2_PCD3D_SM6.upipelinecache` so shaders compile fresh.
5. **Verify Game Files & Run Vanilla Once:**
   * In Steam: **Properties -> Installed Files -> Verify integrity of game files** (confirming both the base game and **Cost of Hope** DLC verify cleanly).
   * Launch S.T.A.L.K.E.R. 2 once from Steam until the main menu loads, then exit.

---

## 📦 Step 2 — Set Up Wabbajack & Download `[T.O.T.F.Z.]`

1. **Nexus Mods Account:** Log into your [Nexus Mods](https://nexusmods.com) account (a **Nexus Premium** account automates all 167 downloads; a Free account works too, but requires clicking through each download manually).
2. **Download Wabbajack (`v4.3.2.0` or newer):**
   * Grab the latest release from [wabbajack.org](https://wabbajack.org).
   * Place `Wabbajack.exe` in a clean root folder like **`C:\Wabbajack\`** or **`D:\Wabbajack\`** (do **not** run it from `Desktop`, `Downloads`, `OneDrive`, your game folder, or other system protected locations.).
   * Open Wabbajack, go to **Settings** (gear icon), and log into **Nexus Mods**. **Nexus premium is highly recommended for a smooth and automated process.**
3. **Download the `[T.O.T.F.Z.]` Wabbajack File:**
   * Go to the [T.O.T.F.Z. GitHub Releases Page](https://github.com) and download the latest **`.wabbajack`** file (`T.O.T.F.Z..-The.Radioactive.Bin.v0.0.1.-WIP-.wabbajack`).

---

## ⬇️ Step 3 — Install `[T.O.T.F.Z.]` via Wabbajack

1. Create a clean installation folder near the root of an SSD (for example: **`E:\TOTFZ\`** or **`D:\Modlists\TOTFZ\`**).
   * ⚠️ **Never** install into your S.T.A.L.K.E.R. 2 Steam folder or `Program Files` or other system protected locations.
2. Open **Wabbajack** -> click **Browse lists** (or **Install From Disk**).
3. Click the **`...` / Install From Disk** button and select the `.wabbajack` file you downloaded.
4. Set your paths:
   * **Modlist Installation Location:** `E:\TOTFZ` 
   * **Resource Download Location:** `E:\TOTFZ\downloads`
5. Click **Install** and wait for Wabbajack to finish downloading and extracting all archives.
6. Once Wabbajack shows **Installation Complete**, close Wabbajack.

---

## 🔧 Step 4 — Pagefile Size

<img width="746" height="1102" alt="Screenshot 2026-12-31 163012" src="https://github.com/user-attachments/assets/82b0559d-6636-4c04-a2b5-9d535b827c31" />

Stability recommendations, set virtual memory (pagefile size):

Recommended for 32 GB RAM:

Min: 20000 MB - 40000 MB  -- Bare minimum 20GB needs to be set.

Press `Windows + R` → type `sysdm.cpl` → `Enter`

`Performance` → `Settings` → `Advanced` → `Virtual memory` → `Change…`

Disable `Automatically manage...` → Custom size: Initial 20480 / Maximum 40960

Set → Apply → OK → Restart

[Follow instructions here if you don't know how to set it up yourself.](https://www.tomshardware.com/news/how-to-manage-virtual-memory-pagefile-windows-10,36929.html)

---

## ▶️ Step 5 — Launching & Playing `[T.O.T.F.Z.]`

1. Open your installation folder (`E:\TOTFZ\`) and run **`ModOrganizer.exe`**.
   * *(Accept the NXM link (Nexusmods) association if prompted).*
2. Ensure **`[T.O.T.F.Z.] - The Radioactive Bin v0.0.1-WIP-`** is selected in the top-left **Profile** dropdown.
3. Ensure **S.T.A.L.K.E.R. 2: Heart of Chornobyl** is selected in the top-right executable dropdown, then click **Run**.
4. **Always launch the game through Mod Organizer 2** (launching from Steam directly will load vanilla S.T.A.L.K.E.R. 2).
5. **Always ensure the game's executable is correctly set up**, or your game won't launch, here is mine as an example.

   
<img width="946" height="458" alt="image" src="https://github.com/user-attachments/assets/8bc34d43-b431-48ef-aaa0-651155b3fef1" />


7.  **NEVER SKIP TO DLC**, always start your game from the beginning on a new save, do not skip to DLC, issues will be plenty.


<img width="2450" height="1357" alt="Screenshot 2026-12-30 162023" src="https://github.com/user-attachments/assets/3c281b4d-8cb4-4b4a-842b-01d2ae02d193" />



8. **NEVER USE CUSTOM RULES**, Veteran and IRONMAN are the recommended difficulties, never choose CUSTOM RULES, there will be issues. NOTE: Ironman currently has some random "injuries" related issues at the start of a save, so play on Veteran until it's addressed, or try your luck.


<img width="2497" height="1418" alt="Screenshot 2026-12-30 162130" src="https://github.com/user-attachments/assets/4efe36e6-3b12-4706-bcaf-7a04acb68099" />


7. Recommended FOV 105


   <img width="1192" height="197" alt="Screenshot 2026-12-30 170357" src="https://github.com/user-attachments/assets/4f297f1f-e2a4-4471-9182-2f3bea32b9cf" />


8. [Zone Essentials](https://www.nexusmods.com/stalker2heartofchornobyl/mods/3010) - it's highly recommended that you read up on the controls and features of this mod.

9. Environment Audio Controls settings can be found in Main Menu -> Options -> Sound ; this is related to [Environment Audio Controls](https://www.nexusmods.com/stalker2heartofchornobyl/mods/3018) and [Environment Birds (new Night Birds)](https://www.nexusmods.com/stalker2heartofchornobyl/mods/2975)

  <img width="1455" height="1300" alt="Screenshot 2026-12-30 174524" src="https://github.com/user-attachments/assets/9bc5c06d-4b51-4a4d-a56f-68bbb68d1d8c" />

10. `K` brings over the Skill Tree menu, this is where you'll do the build customization. I highly advise you rebind to another key like `0` that does not interfere with anything; `K` has a PDA tab and also Power System UI for Lootable Zone.
    For Skill Tree you can rebind by clicking on the "Window Key" UI element, Lootable Zone's keybind can be changed in MCM.

  <img width="2554" height="1439" alt="Screenshot 2026-12-30 180923" src="https://github.com/user-attachments/assets/ae3555ab-71c0-4df2-90e0-a372c82263c3" />

<img width="2554" height="1439" alt="Screenshot 2026-12-30 180923" src="https://github.com/user-attachments/assets/74f3b023-78e7-4518-b86c-d1b5b39f06b5" />


11. It's imperative that you understand Lootable Zone and Craftable Zone ; or Lootable Zone at the bare minimum. I recommend reading [Lootable Zone Wiki](https://app.notion.com/p/Lootable-Zone-Wiki-3cd9b3bade3c8194af99df85e9e3c3d5) for Craftable Zone and Lootable Zone related information. You'll have to turn off the bolt system for some specific anomalies before you reach Zalissya and/or before you get some bolts; this is the nature of Lootable Zone.

12. Sitting by a campfire will slowly regenerate your HP, keep that in mind, while you're looking at the image bellow, take a minute to familiarize yourself with the new HUD.

    <img width="807" height="733" alt="Screenshot 2026-12-30 182024" src="https://github.com/user-attachments/assets/ee1e5e5e-4b11-44c0-a2b1-6190a54e7521" />

<img width="2524" height="404" alt="Screenshot 2026-12-30 182211" src="https://github.com/user-attachments/assets/9564285c-1b00-45b4-93e7-2e7a7c363192" />


13. 3D PDA is a thing, but keep in mind that you still need a battery to use the PDA, see Lootable Zone Wiki.

    <img width="2555" height="1437" alt="Screenshot 2026-12-30 182326" src="https://github.com/user-attachments/assets/87e4c477-4786-4f9c-b020-7aec8bff4eb7" />

14. `Z` and `C` are keybinds used for leaning and [Unarmed Lean](https://www.nexusmods.com/stalker2heartofchornobyl/mods/2923) is a thing; `RightALT` is used for Free Look.
15. `RightALT` + `T` enters Ammo Check animation; you can use this to check your ammo in Immersive Mode or if you turn off the HUD.

    <img width="1591" height="808" alt="Screenshot 2026-12-30 183420" src="https://github.com/user-attachments/assets/e2e3ce5d-ec66-4030-ab2d-588569399bad" />


> ⏳ **Important:** When closing S.T.A.L.K.E.R. 2, wait for MO2 to unlock on its own — do **not** force-close MO2 or click "Unlock" while the game is shutting down.

##  Step 6 — Troubleshooting in-game issues

When you start the game, you will most likely notice that:
1. You have no sound once you get into a save, to fix this press `ESC` to go into the menu and go exit the menu after, sound should now return.
2. You have no bolts to throw, to fix this, press `B` or `ESC` if `B` refuses to open MCM and enter `MCM` -> Lootable Zone -> toggle off Bolt System; toggle it on again if you want to play with the Bolt System, but toggling it off once is necessary to be able to start playing and bypass the initial anomaly.
   
<img width="2468" height="1313" alt="Screenshot 2026-12-30 162541" src="https://github.com/user-attachments/assets/66d18ff1-33c4-4e63-8897-97f1fa856290" />

<img width="2204" height="1348" alt="Screenshot 2026-12-30 162450" src="https://github.com/user-attachments/assets/a01522cd-4b50-45d2-9491-f6f9efa81bbf" />

3. Your knife and lantern/flashlight are not usable, this is due to Lootable Zone, I highly recommend you read the [Lootable Zone Systems Guide](https://app.notion.com/p/5-Gameplay-Systems-3cd9b3bade3c81e5bd44e4957a8b46ed) ; I recommend reading [Lootable Zone Wiki](https://app.notion.com/p/Lootable-Zone-Wiki-3cd9b3bade3c8194af99df85e9e3c3d5) for Craftable Zone and other information as well.
4. You have issues with your backpacks, this is because you didn't read the Lootable Zone wiki and didn't pre-load backpacks in MCM.

<img width="1112" height="994" alt="Screenshot 2026-12-30 174845" src="https://github.com/user-attachments/assets/9be2347b-941f-4920-bc78-89eed05affd6" />

   
6. Your shooting doesn't work, it's probably due to Lootable Zone's bolt system being unchecked, I get that it's not something everyone likes, but it's part of the collection and the mod, check it if you can't shoot.
7. Your saving doesn't work as normal or you crash when loading a save; as far as I recall [Better Ballistics Redux](https://www.nexusmods.com/stalker2heartofchornobyl/mods/129) is the reason and it also states: Ironman difficulty save has to be manually created in the pause menu, as auto-saving is disabled in this mode. Play until you get a proper save in Zalissya or somewhere safe and try loading into it.
8.  You can't bring the [HARDENED - Skill Tree](https://www.nexusmods.com/stalker2heartofchornobyl/mods/3533) menu up because of the PDA; known issue. Open the PDA, close the PDA and hit `K` as it closes, it's a little finicky and requires some timing, but you'll get there after a couple of tries. I'll fix it eventually.
9.  You don't have collision on some trees; This is a known issue with More Realistic Forest, Dead Trees and/or Untamed Zone; The only way to fix it is to wait for mod updates.
   
---

## Reshade:

[XRF Visual Manager](https://www.nexusmods.com/site/mods/2550) for the custom ReShade shader the collection is built in mind with. This should normally be provided directly through the wabbajack modlist compile, but here it is, in case it's somehow not.
The preset is set for vibrant colors, if you dislike that and would like your saturation toned down, feel free to tweak it to your liking.

<img width="2553" height="1437" alt="Screenshot 2026-12-30 162927" src="https://github.com/user-attachments/assets/80293649-cd0b-4690-b0f4-731416e62cc8" />

---

## ⚙️Reshade Keybindings:

`Insert` - Reshade Overlay 
`Page Up` - Effect Toggle
`Page Down` - Effect Reload
Keybinds subject to changes.

If Reshade doesn't want to load the shader and/or preset, make sure Start-up preset, Effect search paths and Texture search paths are correctly set up. If you don't know how to set them yourself, feel free to ask for help on discord.

---

## 🚨Troubleshooting Launch/Shader Compilation issue:


 If you can enter the game but can't get back in, remove the `%localappdata%\stalker2\Saved\STEAM` folder, I believe this is the folder with the actual save data, which can interfere with asset load and shader compilation, if they get corrupted for whatever reason.

 If your game refuses to launch or doesn't go past shader compilation at all, clear your `%localappdata%\stalker2\Saved\SaveGames` ; for whatever reason, corrupt files can prevent shader compilation on boot.
 
 If that fails try deleting `%localappdata%\Stalker2\Saved\Config` some config files can also prevent asset load and shader compilation on boot.
 
 If all else fails, your best bet is to clear the entire `%localappdata%\stalker2\Saved`  folder entirely. NOTE: This will delete your save files and your settings, so make a backup just in case.

 You can also try clearing the MO2 `Overwrites` folder.

 <img width="2557" height="1389" alt="Screenshot 2026-12-30 175633" src="https://github.com/user-attachments/assets/1aa81213-412b-4181-b486-1238c93ac256" />

 
If your game still refuses to launch, ask on discord directly.

---

## 🔧 Built-In MO2 Tools & Customizing the List

**[T.O.T.F.Z.]** ships with custom MO2 tools and plugins, to make managing S.T.A.L.K.E.R. 2 mods easier:

* **Duplicate Your Profile Before Editing:** In MO2, click **Profiles -> Manage**, copy the official `[T.O.T.F.Z.]` profile, and name it `Personal [NoDelete]` before adding or disabling mods.
* **Automatic `.pak` Load Order Sync (`Stalker 2 — Sync Pak Load Order`):** Unreal Engine 5 loads `.pak` files alphabetically rather than by MO2 priority. This list includes a built-in plugin under **Tools (puzzle piece) -> Stalker 2 — Sync Pak Load Order** (which should also run automatically on launch) to prefix `.pak`/`.utoc`/`.ucas` archives with their exact MO2 priority numbers.

<img width="549" height="226" alt="Load Order Sync Pak" src="https://github.com/user-attachments/assets/9afc8ab0-cab6-46a0-8ef9-5588e68b1edb" />

<img width="2557" height="1381" alt="Load Order" src="https://github.com/user-attachments/assets/fd5e57d9-7b71-4648-a94e-9e5c08c3fff7" />


* **Compatibility Checker (`Collection — Compatibility Report`):** Check **Tools -> Collection — Compatibility Report** if you add extra mods to scan for duplicate proxy DLL hooks or broken IoStore `.utoc`/`.ucas` pairs.


---

## ⚙️In-Game Mod Menus:
  * **`F10` or `~` (Tilde):** UE4SS Developer Console
  * **`F4` or `Insert`:** Zonesmith Menu
  * **`B`  :** Mod Configuration Menu
  * **Pause Menu -> MCM:** Mod Configuration Menu (for Emission Tornado, AR Goggles, etc.)

---

## 🗑️ Uninstalling `[T.O.T.F.Z.]`

Because **[T.O.T.F.Z.]** runs inside a self-contained MO2 portable instance:
1. Close S.T.A.L.K.E.R. 2 and Mod Organizer 2.
2. Delete your installation folder (`E:\TOTFZ\`).
3. Your vanilla S.T.A.L.K.E.R. 2 installation remains completely untouched (unless you've somehow messed with it that is).

---

*Welcome to [T.O.T.F.Z.] Stalker, welcome to [The Radioactive Bin](https://discord.gg/r7p2Kz6trJ).*


