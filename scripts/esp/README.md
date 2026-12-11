# Plugin tools

Python that reads and edits `DevilsInTheDetails.esp` directly, with the Creation Kit closed.
Each tool reads one plugin and writes another (`python esp_x.py in.esp out.esp`); back up first,
then copy the result over the plugin in the game's `Data` folder.

Most of these were run once, to make a change that's now in the plugin, and are kept as the
record of how it was made (DESIGN.md names several). The ones to know:

- **`esp_restore_npcs.py in.esp known_good.esp out.esp`**: run after **every** Creation Kit
  save. The CK rewrites the two paratrooper bases (their race becomes SynthGen2RaceValentine,
  among other recalculations); this puts their whole records back from a plugin from before.
- **`esp_take_navmesh.py good.esp cksaved.esp out.esp`**: after a CK save made only for navmesh,
  take just its NAVM records (changed, new, deleted) and NAVI into the last good plugin, so the
  CK's other rewrites (LAND, the templated NPCs, scenes' topics) don't come along. Then
  `esp_restore_npcs.py` and `esp_largerefs.py` aren't needed.
- **`esp_largerefs.py in.esp out.esp`**: also after every CK save. The plugin overrides the
  Commonwealth's worldspace record (for the barricade door north of Lexington), and the CK writes
  it without Fallout4.esm's large-reference table (RNAM), which wipes the table for the whole
  Commonwealth and made vanilla interior-to-exterior loads slow. This copies it back.
- **`esp_navflat.py in.esp out.esp NAVM_FID FLOOR_Z`**: lays a navmesh's vertices on a floor.
- **`esp_navwrite.py`**: writes the C-130 cabin's navmesh (a flat grid over the whole floor).
- **`esp_paving.py`**: Hanscom's graded terrain, paving and buildings into the plugin, from
  `out/hanscom/` (`make_hanscom_paving.py`, `make_hanscom_buildings.py`).
- **`esp_crop.py`**: Hanscom cut down to the first act's cells (plus three cells of scenery
  round them), everything in the other cells removed. Hanscom's build from there, on a plugin
  without the doors: `esp_crop.py`, `esp_road_paint.py`, `esp_roads.py` (the raised streets
  from `make_hanscom_roads.py`), `esp_edge_door.py`, `esp_edge_ring.py`, `esp_edge_gate.py`,
  `esp_perimeter.py`, `esp_ground_paint.py`.
- **`esp_edge_door.py`**: the road between the Commonwealth and Hanscom, a pair of linked load
  doors (junk-wall barricades): one on the elevated highway north of Lexington, at the map's
  border (overriding the Commonwealth's world record, without its offset tables, and its
  persistent cell), one where Langley Road leaves Hanscom's south edge. Run once.
- **`esp_edge_gate.py`**: Hanscom's end of that road made a Devils checkpoint (chain-link fence
  and gate, Jersey barriers, sandbags, a guard tower) in place of the junk walls; the door gets a
  fresh ID and the Commonwealth door is pointed at it. Run once, after `esp_edge_door.py`.
- **`esp_perimeter.py`**: Hanscom's perimeter fence, the whole way round inside the map's edge
  and joined to the checkpoint (run `esp_edge_gate.py` first), with junk walls at street
  crossings, patched sections, corner towers, the settlement quest's breach, and a border
  region at the edge (listed in every map cell's XCLR). Run once. Its note on rotations: the game's is world = Rx(-rx) Ry(-ry)
  Rz(-rz) local (found from vanilla fence panels on slopes).
- **`esp_edge_ring.py`**: a ring of filler terrain cells (3 wide) round Hanscom, the edge's
  heights eased to the world's default land, so the map doesn't end in a gap. Run once, after
  any terrain change to the map's edge cells (it reads their heights).
- **`esp_roads.py`**: Hanscom's streets into the plugin (`out/hanscom/roads.json`), the terrain
  they regraded, and fresh bounds for the regenerated paving and buildings. Safe to run again,
  but it puts the street meshes back: follow it with `esp_road_paint.py`.
- **`esp_road_paint.py`**: Hanscom's streets painted on the terrain with vanilla's asphalt
  (`out/hanscom/road_paint.npy`, from `make_hanscom_road_paint.py`), and the street meshes out.
  Run once (it refuses cells already painted).
- **`esp_ground_paint.py`**: all of Hanscom's ground painted with vanilla's landscape textures
  (`out/hanscom/ground_paint.npz`, from `make_hanscom_ground.py`), the streets' asphalt included;
  replaces the terrain's layers, so it supersedes `esp_road_paint.py`'s. Safe to run again.
- **`esp_mock_door.py`**: jump school's mock door (a sawdust pit with a mock fuselage on posts,
  `MockDoor.nif` from `make_mock_door.py`) on the East Ramp in front of jump school, from
  `out/hanscom/mockdoor.json`. Run once (it refuses a plugin that has it).
- **`esp_airborne.py`**: Sergeant Airborne at the mock door, his black hat (`BlackHat.nif`
  from `make_black_hat.py`) and outfit. Run once, after `esp_mock_door.py`. His base is in
  `esp_restore_npcs.py`'s list.
- **`esp_jumpschool.py`**: the mock door working: its doorway activator and landing marker,
  "All the Way"'s stages 15 and 20 (objectives, Sergeant Airborne as alias 2), his greetings.
  Run once, after `esp_airborne.py`; then `make_silent_voice.py` for his lines.
- **`esp_airborne_talk.py`**: Sergeant Airborne's greetings moved into their own quest
  (`DevilsJumpSchoolTalk`) and given a conversation scene, so they show in dialogue. Run once,
  after `esp_jumpschool.py`; then `make_silent_voice.py` (it also installs the SEQ file).
- **`esp_tower.py`**: the 34-foot tower (`make_tower.py`): the tower, its door activator, the ride's
  platform and path markers, the yell message (and a Player alias on `DevilsJumpSchoolTalk`).
  Run once, after `esp_airborne_talk.py`.
- **`esp_tower_jump.py`**: the tower door's prompt made "Jump" (one press: yell, then go).
  Safe to run again.

The libraries:

- `esplib.py`: parse a plugin into groups and records, edit subrecords, write it back (group
  sizes recomputed; compressed records handled).
- `vmadlib.py`: script data (VMAD): parse, build, object arrays.
- `esmrec.py`, `esmscan.py`: read records from `Fallout4.esm`.
- `landh.py`: terrain heights from a worldspace's LAND records.

Paths in some tools are the author's (the repo at `C:/source/repos/BraggMap`, the game at
`C:/Steam/steamapps/common/Fallout 4`); change them to yours.
- **`esp_airborne_lines.py`**: Sergeant Airborne's lines corrected in place (and in the voice
  lists). Safe to run again.
- **`esp_greet_trace.py`**: a diagnostic, DevilsGreetTrace on every greeting (logs how the
  conversations start). `--remove` takes it off.
- **`esp_greet_activation.py`**: every greeting waits for the player to talk first
  ("Requires Player Activation"). Safe to run again.
- **`esp_tower_hat.py`**: the 34-foot tower's black hat, his talk (`DevilsTowerTalk`), "All the
  Way"'s stages 25 and 30 and objective 25. Run once; then `make_silent_voice.py`.
- **`esp_trust.py`**: the Devils' trust, the count toward the settlement ("Earn the Devils'
  trust (1/3)"): globals, the quest `DevilsTrust` and its script, jump school counted at the
  tower. Run once.
- **`esp_tower_trolley.py`**: the 34-foot tower's trolley on the cable and the risers from it
  (`make_tower.py`'s TowerTrolley.nif, TowerRisers.nif), and the tower door's script told of
  them. Run once.
- **`esp_breach.py`**: "Mending Fences", the breach in the south fence (trust task 3): the quest
  `DevilsBreach` and its script, the construction barrier you patch it at (`DevilsBreachPatch`),
  three junk walls across the gap (disabled till then), the raiders' spawn markers, the junk lists
  (`DevilsJunk00`..), and Brannock's line that starts it. Run once; then `make_silent_voice.py`.
- **`esp_breach_choice.py`**: Brannock asks about the breach instead of handing it out: its own
  scene (I'll fix it / Where is it? / Why me? / Not my problem), and "no" is stage 5, after which
  he doesn't ask again. Run once, after `esp_breach.py`; then `make_silent_voice.py`.
- **`esp_land_seams.py`**: closes cracks between terrain cells (neighbours' copies of an edge a
  height step apart), setting every shared vertex to the highest copy. Safe to run again; run it
  after any tool that changes terrain heights.
- **`esp_breach_materials.py`**: the breach takes 5 wood, 5 steel and 2 rubber (components, as a
  workbench counts them) instead of 10 junk; the junk lists go. Run once, after
  `esp_breach_choice.py`.
- **`esp_locations.py`**: Hanscom's locations, like the Commonwealth's towns: Hanscom Field
  (under the Commonwealth's location; the worldspace's own) and its areas,
  Hangar 1715, the Recruiting Station, the Jump School and the DRMO, by whole cells; an encounter
  zone each (level 5 up, no cap; the Devils' ground never resets); map markers for all but the
  Jump School. Run once.
- **`esp_location_parent.py`**: puts Hanscom Field back under the Commonwealth's location (and
  takes off `LocTypeWorld`) in a plugin from when it was top-level. Safe to run again.
- **`esp_world_map.py`**: a worldspace's Pip-Boy map (the Pip-Boy also needs the worldspace's
  `LODSettings\<editor ID>.LOD`, which `make_hanscom_map.py` writes): its texture (`ICON`) and the cells it covers
  (`MNAM`, north-west and south-east, inclusive). Hanscom's by default; the map from
  `scripts/make_hanscom_map.py`. Safe to run again.
- **`esp_leak.py`**: the leak, part one (`DevilsLeak`, "The Leak", trust task 2): four recruits in
  a line out from Brannock (Tom Kessler, the scout; Vic; Dunbar; Skeeter) with their talk and
  their footlockers, Brannock asking, the clues (stages 20 and 30; two are proof), the accusation
  and handing Kessler over. Scripts `DevilsLeak.psc`, `DevilsLeakNote.psc`. Run once; then
  `make_silent_voice.py`. The recruits' bases are in `esp_restore_npcs.py`'s list.
- **`esp_leak_bunks.py`**: the recruits' bunks in the recruiting station (the hangar behind
  Brannock): four vanilla military cots (`DevilsRecruitCot`, no workshop script) along the inside
  of its west wall toward the back, one owned by each recruit, and his footlocker at the foot of
  it. Run after `esp_leak.py`; run again, it moves what's there.
- **`esp_leak_night.py`**: night at the recruiting station. Sleep (22:00, 8 hours, in his own
  cot) and evening sandbox (19:00, 3 hours, round the cots) packages ahead of the recruits'
  stay-in-line one; Brannock's cot past theirs and his sleep (midnight, 6 hours). New form IDs
  for the footlockers (saves keep persistent references where they were). Run once, after
  `esp_leak_bunks.py`.
- **`esp_group_order.py`**: the top groups in the game's order. A persistent reference whose
  base's group comes after WRLD never shows (the footlockers); scripts that add a group append
  it at the end, so run this after them. Safe to rerun.
- **`esp_package_month.py`**: every scheduled package of ours, its schedule's month byte 0 (FF:
  never runs, tested). Also takes `esp_ai_test.py`'s test packages out. Safe to rerun.
- **`esp_ai_watch.py`** (`--off` to remove) and **`esp_ai_test.py`**: debugging. The first puts
  `DevilsAIWatch.psc` (logs each actor's running package every 10 s) on Brannock and the
  recruits; the second gave each recruit a different test package.
- **`esp_leak_walks.py`**: the leak's night walks. Kessler (02:00) to his dead drop, an empty
  vanilla mailbox in the alley past the jump school, where he leaves `DevilsLeakDropNote` (stage
  40) once the quest's on (`DevilsLeakDrop.psc` on his base); Skeeter (23:00) to the north fence,
  a Jet dealer outside it enabled only while he's there (`DevilsJetRun.psc`). Sandbox packages
  near a reference, ahead of the sleep; stage 40's journal entry. Run once, after
  `esp_leak_night.py`.
- **`esp_leak_spread.py`**: the cots 180 apart, not 110 (a cot is 68 wide; the middle two couldn't
  be got into), Brannock's at 1300 along; cots and footlockers get fresh form IDs and the sleep
  packages follow. Run once, after `esp_leak_walks.py`.
- **`esp_leak_jet.py`**: Skeeter's Jet run, findable: a gap in the north fence where they meet,
  the dealer at it (fresh IDs for him and Skeeter's spot), the dealer's greeting, stages 35
  (seen) and 36 (Skeeter owns up), his confession and Brannock's answer after it. Writes
  `out/voice/lines_leak_jet.json`. Run once, after `esp_leak_spread.py`.
- **`esp_leak_mailbox.py`**: Kessler's drop moved from the alley to the jump school's front
  north-east corner (OSM's footprint corner), fresh form ID; his package and script follow. Run
  once, after `esp_leak_jet.py`.
- **`esp_leak_drop_return.py`**: Kessler walks to the drop and back: global DevilsKesslerDropDone
  gates his drop package; `DevilsLeakDrop.psc` sets it at the mailbox. Run once, after
  `esp_leak_mailbox.py`.
- **`esp_nav_weld.py in.esp out.esp NAVM_FID ...`**: joins open edges inside one navmesh whose ends
  meet within a few units (drawn in the CK without snapping), so actors walk across. Used on the
  jump school's doorway (01014580). Check the result's connectivity afterwards.
- **`esp_blackhat_night.py`**: the black hats sleep 22:00 to 06:00 in cots on the jump school's
  back wall; at night a woken one sends Nate off (greeting + one-choice scene), and the mock door
  and tower door refuse. Run once, after `esp_leak_mailbox.py`.
- **`esp_leak_turn.py`**: the leak's other ending: Kessler turned, the false schedule, the ambush on
  the gate road (`DevilsAmbushTrooper`, `DevilsPackBrahmin`, crates, one enable parent), stages 55
  and 65 to 90. Run once, after `esp_blackhat_night.py`; then `make_silent_voice.py`.
- **`esp_leak_raiders.py`**: the ambush's raiders start on the open road, in sight of the caravan, not
  behind the building (they stuck there); fresh form IDs for their markers. Run once, after
  `esp_leak_turn.py`.
- **`esp_leak_hints.py`**: the flare in Kessler's footlocker counts as the schedule does, and Brannock
  says what's missing when Nate names Kessler too soon. Run once, after `esp_leak_raiders.py`; then
  `make_silent_voice.py`.
- **`esp_drive.py`**: the recruiting drive, part one: quest `DevilsDrive`, Brannock's ask, the "Recruit"
  perk and who it shows on, the trip's packages, aliases and markers. Run once, after
  `esp_leak_hints.py`; then `esp_group_order.py` and `make_silent_voice.py`.
- **`esp_vault_test.py`**: the Hanscom vault's first test build: interior cell `DevilsHanscomVault`
  laid out in Vault 114's frame, with Vault 114's gear door room, gear door, stairs, collision and Pip-Boy
  console copied as they stand (the console on its own base, `DevilsVaultConsole`, with our script); a bare
  concrete passage outside the door (vanilla `BldConc` kit) with a load door to the command post's east face;
  the entry hall from the vault kit (`VltRmRes`, placed tile by tile: walls where a tile's neighbour isn't
  in the room, corner trims at inside corners); Corporal Snuffy (`DevilsSnuffy`, a vanilla Mr. Handy) and
  his talk (`DevilsVaultTalk`). Run once, then `esp_group_order.py` and `make_silent_voice.py --install`.
  `esmcells.py` reads Fallout4.esm's interior cells for it.
- **`esp_vault_number.py`**: the vault is Vault 66: a material swap for the gear door's number
  (`DevilsVaultGearDoor66Swap`) on a copy of its base (`DevilsVltGearDoor66`), and the gear room's
  swap (`DevilsVaultGearRoom66`: Vault 114's damage theme plus the "Vault" sign). Run once, after
  `esp_vault_test.py`; the materials and textures are `make_vault_number.py --install`'s.
- **`navpieces.py plugin.esp X,Y ...`**: which connected piece of Hanscom's navmesh each point is
  on (a library too): actors can only walk between points on the same piece.

Checking a layout without the game: `scripts/vault_preview.py out.png --esp plugin.esp --cell <editor ID>`
draws an interior's pieces from above (walls dark, floors light, a 256 grid), from the real meshes.

Compiling a script: copy it to the game's `Data/Scripts/Source/User` first. The compiler takes the
copy there over one on the import path, and says it succeeded either way.
