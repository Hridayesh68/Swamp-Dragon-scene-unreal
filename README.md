# Capstone — Unreal Engine 5 Red Dragon Boss Encounter

Unreal Engine 5 Third Person project featuring an interactive Red Dragon boss (`BP_redDragon`) in `/Game/ThirdPerson/Lvl_ThirdPerson`, complete with state-driven animations, world-space flight/dive movement, continuous flamethrower VFX, spreading ground fire, damage handling, and synchronized dragon audio.

---

## Summary of Implemented Features

### 1. Project Setup & Version Control
- Configured **Unreal MCP** (`http://127.0.0.1:8000/mcp`) for live editor inspection and Blueprint/Niagara authoring.
- Initialized Git repository with an Unreal Engine [`.gitignore`](.gitignore) excluding `Binaries/`, `DerivedDataCache/`, `Intermediate/`, `Saved/`, `Build/`, IDE files, and logs.

### 2. Dragon Skeletal Mesh, Montages & Animation Blueprint
- **Skeletal Mesh (`/Game/Characters/Dragon/SK_RedDragon_Animated`):**
  - Added `MouthSocket` on the `jaw` bone for mouth-aligned fire breath VFX and audio.
- **Animation Montages (using `DefaultSlot` on `SK_RedDragon_Animated_Skeleton`):**
  - `SK_RAM_Rig_Dragon_TailSwipe_Montage` (existing)
  - `Dragon_ClawSwipe_Montage` (`1.625s`)
  - `Dragon_FireBreath_Montage` (`2.458s`)
- **Animation Blueprint (`/Game/Animations/dragon_anim`):**
  - Added `Slot 'DefaultSlot'` in `AnimGraph` so attack montages blend over locomotion.
  - Added state variables (`IsAwake`, `IsWakingUp`, `IsWalking`, `IsDiving`, `IsDead`) synced from `BP_redDragon` in `EventBlueprintUpdateAnimation`.
  - Wired `AnimGraph` pose cascade: `locomotion` (`Idle` / `Fly`) → `IsDiving` (`Dragon_Dive`) → `IsWalking` (`Dragon_Walk`) → `IsWakingUp` (`WakeUp`) → `IsAwake` (`SleepLoop`) → `DefaultSlot` → `IsDead` (`Death`, non-looping) → `OutputPose`.

### 3. Grounding & World-Space Flight / Dive Movement
- **Fixed Floating Issue:**
  - Adjusted `BP_redDragon` `CollisionCylinder` (`CapsuleHalfHeight = 200.0`, `CapsuleRadius = 150.0`) and `CharacterMesh0` `RelativeLocation = (0, 0, -200.0)` so the dragon's feet sit flush on the capsule bottom.
  - Replaced the static `SkeletalMeshActor` in `Lvl_ThirdPerson` with `BP_redDragon_Boss` at `(-530, -570, 200)` on the `Z = 0` floor.
  - Initialized `CharacterMovementComponent` (`CharMoveComp`) in `MOVE_Walking` on `EventBeginPlay` and stored `HomeLocation`.
- **World-Space Flight Sequence (`FlightPhase` + `VInterpTo` / `RInterpTo`):**
  - **Takeoff (`FlightPhase = 1`):** Switches to `MOVE_Flying` and ascends smoothly to `HomeLocation + (0, 0, 800)` while turning toward the player.
  - **Dive (`FlightPhase = 2`):** Transitions to `IsDiving = true`, swoops toward `PlayerLocation + (0, 0, 260)` aiming at the player during fire breath.
  - **Landing (`FlightPhase = 3 → 0`):** Returns to `HomeLocation`, levels pitch/roll, and restores `MOVE_Walking`.

### 4. Boss Combat AI, Continuous Flamethrower, Ground Fire & Health
- **Combat Sequence (`BP_redDragon` `EventTick`):**
  - **Sleep → WakeUp:** Starts asleep (`SleepLoop`). When player approaches within `1500` units, plays `WakeUp` (`2.46s`).
  - **Directional Melee (`<= 650` units):** Plays `Dragon_ClawSwipe_Montage` when player is in front (`DotProduct >= 0`) or `SK_RAM_Rig_Dragon_TailSwipe_Montage` when player is behind (`DotProduct < 0`).
  - **Aerial Fire Breath (after 3 melee attacks):** Flies up, dives, and breathes fire for `4.0s`.
- **Continuous Flamethrower (`/Game/Vefects/Free_Fire/Shared/Particles/NS_Dragon_Flamethrower`):**
  - Duplicated from `NS_Fire_Big` with `Infinite` loop behavior and `Local` `+X` cone velocity (`850..1450` speed) on `NE_Flame_01` and `NE_Flame_02`.
  - Attached to `MouthSocket` via `FireBreathVFX` (`bAutoActivate = false`).
- **Spreading Ground Fire & Player Damage (`TickFireBreath` timer at `0.15s`):**
  - `SphereTraceByChannel` (`1500` units, `Radius = 110`) along `MouthSocket` forward applies `8.0` damage (`ApplyDamage`) to the player.
  - `LineTraceByChannel` (`1800` units with random spread) spawns `NS_Fire_Floor_01` + 2 radial `NS_Fire_Floor_02` patches (`bAutoDestroy = true`) spaced `>= 150` units apart.
  - Timer is cleanly cleared (`ClearandInvalidateTimerbyHandle`) when breath ends or on death.
- **Health & Death (`EventAnyDamage`):**
  - `Health = 100.0`. At `Health <= 0`, sets `IsDead = true`, stops montages/timers/VFX/audio, restores `MOVE_Walking`, disables capsule collision, and plays `Death`.

### 5. Dragon Audio (`/Game/sounds/`)
- **Wake-Up Roar:** `dragon-studio-epic-dragon-roar-364481` plays on wake-up.
- **Melee Growl:** `dragon-studio-dragon-growl-364483` plays on `ClawSwipe` and `TailSwipe`.
- **Wing Flapping (`WingAudio`):** `dragon-studio-dragon-wings-flapping-478385` plays during `FlightPhase` takeoff/dive and stops on landing/death.
- **Fire Breath (`FireAudio`):** `dragon-studio-dragon-breathing-fire-364475` plays from `MouthSocket` while `FireBreathVFX` is active and stops when breath ends or on death.
