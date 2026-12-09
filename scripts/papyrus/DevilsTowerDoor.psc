Scriptname DevilsTowerDoor extends ObjectReference
{The 34-foot tower's door (DESIGN.md, "The 34-foot tower"; the author, 2026-11-27). Nate stands in
the door, yells out his name and roster number, and jumps; the harness catches him and he rides
the cable down to the berm.

Nate stands on Platform, an invisible floor in the doorway whose collision is keyframed, so it
slides and carries him (a fixed body only jumps to the end of a TranslateTo and leaves him
behind: tested 2026-11-30); its top is just over the deck, so he stands on it, not the deck. One
use of the door ("Jump", in power armor, standing on it): he yells, and goes. The door's slab
(this) is disabled; the platform carries him out of the door past the deck's edge, drops past
Caught, snaps back up and bounces as the harness catches him (the author found it too smooth),
then rides down the cable to End, picking up speed, and stops short on the berm. The platform
has invisible walls at its front and sides, so he can't slide off it. His first jump gives XP. His movement is off from the step out to the berm, so he can't walk off it. Then it goes
back up for the next man.

Goes on the DevilsTowerDoorExit activator (an invisible slab across the doorway).}

ObjectReference Property Platform Auto Const Mandatory
{DevilsTowerRide: the moving floor.}

ObjectReference Property StartMarker Auto Const Mandatory
ObjectReference Property CaughtMarker Auto Const Mandatory
ObjectReference Property EndMarker Auto Const Mandatory

ObjectReference Property Trolley Auto Const
{DevilsTowerTrolleyRef: the pulley block on the cable, waiting by the anchor (its editor place).}
ObjectReference Property Risers Auto Const
{DevilsTowerRisersRef: the risers, hanging from the trolley to his shoulders; shown from the catch.}
float Property Harness = 405.9 Auto Const
{His feet under the cable (make_tower.py's HARNESS), game units: the trolley rides this far over him.}
float Property ChaseStep = 0.2 Auto Const
{Seconds between the risers' turns at catching up with him (see FollowFor).}

Message Property YellMessage Auto Const Mandatory
{DevilsTowerYell: his name (the Player alias) and his roster number, yelled.}

ReferenceAlias Property PlayerAlias Auto Const Mandatory
{DevilsJumpSchoolTalk's Player alias, for the message's name: filled here, since an alias added
to a quest that's already running stays empty.}

float Property DropSpeed = 1000.0 Auto Const
{Units a second, the fall out of the door till the risers come taut.}
float Property Overshoot = 55.0 Auto Const
{Units he falls past Caught before the harness snaps him back up.}
float Property SnapSpeed = 800.0 Auto Const
{The snap back up: the opening shock.}
float Property RideSpeed = 420.0 Auto Const
{Units a second down the cable (6 m/s): it starts at 0.7 of that, and ends at 1.1.}
float Property StepSpeed = 260.0 Auto Const
{Units a second, out of the door: a hard exit.}
float Property YellSeconds = 2.0 Auto Const
{From the yell to the jump.}
float Property EdgeAhead = 63.0 Auto Const
{The deck's edge outside the door, ahead of the platform's start (make_tower.py's path, "edge").}
float Property Clear = 40.0 Auto Const
{How far past the edge he's carried before the drop (his capsule in power armor, and some).}
float Property PlatformX = 50.0 Auto Const
float Property PlatformBack = 105.0 Auto Const
float Property PlatformFront = 30.0 Auto Const
{Where he must stand to go, round the platform's origin (its top at the door; TowerRide.nif is
0.55 m either side, 1.4 m back and 0.6 m forward of it), in units: in the shed, in the door.}
Quest Property MyQuest Auto Const
{DevilsRecruiting ("All the Way"): his briefing (StageBriefed) before he jumps; his first jump
passes him (StageDone, ObjectiveJump).}
int Property StageBriefed = 25 Auto Const
int Property StageDone = 30 Auto Const
int Property ObjectiveJump = 25 Auto Const
int Property XP = 100 Auto Const
{Experience for his first jump off the tower (the author, 2026-11-30: "we should be giving points
for finishing tasks"), as vanilla's XPFactionRadiantBigger (100).}
DevilsTrust Property Trust Auto Const
{Passing the tower counts toward the Devils' trust: it makes the player airborne.}

int doorState = 0                       ; 0 waiting, 1 jumping
InputEnableLayer controls
float standLy                           ; where he stood on the platform, along it (units)

Event OnCellAttach()
	If doorState == 0
		Platform.MoveTo(StartMarker)      ; a save keeps where it was moved; the plugin may have changed
		ParkTrolley()
	EndIf
EndEvent

Event OnActivate(ObjectReference akActionRef)
	Actor player = Game.GetPlayer()
	If akActionRef != player || doorState != 0
		Return
	EndIf
	If LightsOut()
		Debug.Notification("Nobody's at the bottom of the tower. Training's at 0600.")
	ElseIf MyQuest && !MyQuest.GetStageDone(StageBriefed)
		Debug.Notification("Sergeant Airborne (below): Nobody goes off my tower without my briefing, recruit! Get down here!")
	ElseIf !player.IsInPowerArmor()
		Debug.Notification("Sergeant Airborne (below): Where's your rig, recruit? Nobody goes off my tower in his pajamas!")
	ElseIf !OnPlatform(player)
		Debug.Notification("Sergeant Airborne (below): Stand IN the door, recruit!")
	Else
		Jump(player)
	EndIf
EndEvent

bool Function OnPlatform(Actor player)
	{Whether he stands on the platform (PlatformX either side, PlatformBack behind its origin to
	PlatformFront ahead of it, its local +y out of the door).}
	float h = Platform.GetAngleZ()
	float dx = player.GetPositionX() - Platform.GetPositionX()
	float dy = player.GetPositionY() - Platform.GetPositionY()
	float dz = player.GetPositionZ() - Platform.GetPositionZ()
	float lx = dx * Math.Cos(h) - dy * Math.Sin(h)
	float ly = dx * Math.Sin(h) + dy * Math.Cos(h)
	Trace("door used: player at local " + lx + ", " + ly + ", " + dz + " from the platform")
	standLy = ly
	Return Math.Abs(lx) <= PlatformX && ly >= -PlatformBack && ly <= PlatformFront && Math.Abs(dz) <= 40.0
EndFunction

Function Trace(string s)
	Debug.Trace("DevilsTowerDoor " + Utility.GetCurrentRealTime() + ": " + s)
EndFunction

Function TracePlatform(string s)
	Trace(s + ": platform at " + Platform.GetPositionX() + ", " + Platform.GetPositionY() + ", " + Platform.GetPositionZ() + "; player at " + Game.GetPlayer().GetPositionX() + ", " + Game.GetPlayer().GetPositionY() + ", " + Game.GetPlayer().GetPositionZ())
EndFunction

Function Grade()
	{The black hat calls out one thing he saw (the author, 2026-11-30: what they grade); the first
	jump passes, "just the once. Don't want to frustrate anyone."}
	int pick = Utility.RandomInt(0, 3)
	If pick == 0
		Debug.Notification("Sergeant Airborne: What kind of door position was that? Hands outside the door, eyes on the horizon, recruit!")
	ElseIf pick == 1
		Debug.Notification("Sergeant Airborne: Tight body position! Chin on your chest, elbows in, not flapping like a chicken!")
	ElseIf pick == 2
		Debug.Notification("Sergeant Airborne: I didn't hear a count! One thousand, two thousand, three thousand, four thousand! Out loud!")
	Else
		Debug.Notification("Sergeant Airborne: Feet and knees together, recruit! You want to break both legs on my berm?")
	EndIf
	If MyQuest && !MyQuest.GetStageDone(StageDone)
		Utility.Wait(3.0)
		Debug.Notification("Sergeant Airborne: ...Good enough. You passed my tower.")
		MyQuest.SetStage(StageDone)
		MyQuest.SetObjectiveCompleted(ObjectiveJump)
		Game.RewardPlayerXP(XP)
		If Trust
			Utility.Wait(2.0)
			Trust.Earn(0, "You're airborne.")
		EndIf
	EndIf
EndFunction

Function Jump(Actor player)
	doorState = 1
	TracePlatform("jump")
	PlayerAlias.ForceRefTo(player)
	YellMessage.Show()
	Trace("yelled")
	Utility.Wait(YellSeconds)

	controls = InputEnableLayer.Create()
	controls.EnableMovement(false)
	Disable()
	float a = Platform.GetAngleZ()
	float ux = Math.Sin(a)                ; the platform's +y, out of the door
	float uy = Math.Cos(a)
	; Out of the door, past the deck's edge, then every point offset by where he stands on it, so
	; he (not the platform's origin) drops to Caught and rides to End.
	float out = EdgeAhead + Clear - standLy
	float sz = StartMarker.GetPositionZ()
	float cz = CaughtMarker.GetPositionZ()
	; The trolley runs out along the cable while he goes out and falls, to be over him as the
	; risers come taut.
	float fallTime = out / StepSpeed + (sz - cz + Overshoot) / DropSpeed
	If Trolley
		float tx = CaughtMarker.GetPositionX()
		float ty = CaughtMarker.GetPositionY()
		float tz = cz + Harness
		float run = Math.Sqrt((tx - Trolley.GetPositionX()) * (tx - Trolley.GetPositionX()) + (ty - Trolley.GetPositionY()) * (ty - Trolley.GetPositionY()) + (tz - Trolley.GetPositionZ()) * (tz - Trolley.GetPositionZ()))
		Trolley.TranslateTo(tx, ty, tz, 0.0, 0.0, Trolley.GetAngleZ(), run / fallTime)
	EndIf
	Platform.TranslateTo(StartMarker.GetPositionX() + ux * out, StartMarker.GetPositionY() + uy * out, sz, 0.0, 0.0, a, StepSpeed)
	Utility.Wait(out / StepSpeed)
	float cx = CaughtMarker.GetPositionX() - ux * standLy
	float cy = CaughtMarker.GetPositionY() - uy * standLy
	TracePlatform("drop")
	Platform.TranslateTo(cx, cy, cz - Overshoot, 0.0, 0.0, a, DropSpeed)
	Utility.Wait((sz - cz + Overshoot) / DropSpeed)
	; Taut: the risers, from the trolley down to him.
	If Trolley && Risers
		Risers.MoveTo(player, 0.0, 0.0, Harness, false)
		Risers.Enable()
	EndIf
	; The opening shock: snapped up, then bouncing in the harness, a little less each time.
	Platform.TranslateTo(cx, cy, cz + Overshoot * 0.3, 0.0, 0.0, a, SnapSpeed)
	FollowFor(player, Overshoot * 1.3 / SnapSpeed)
	Platform.TranslateTo(cx, cy, cz - Overshoot * 0.35, 0.0, 0.0, a, SnapSpeed * 0.5)
	FollowFor(player, Overshoot * 0.65 / (SnapSpeed * 0.5))
	Platform.TranslateTo(cx, cy, cz, 0.0, 0.0, a, SnapSpeed * 0.35)
	FollowFor(player, Overshoot * 0.35 / (SnapSpeed * 0.35))

	; Down the cable, picking up speed in steps. Only ever faster: a change of speed or direction
	; on the way lifts him off the platform for an instant, and he's left behind a little each
	; time (bobbing in stretches dropped him off halfway, 2026-11-30).
	float ex = EndMarker.GetPositionX() - ux * standLy
	float ey = EndMarker.GetPositionY() - uy * standLy
	float ez = EndMarker.GetPositionZ()
	float pathLen = CaughtMarker.GetDistance(EndMarker)
	TracePlatform("ride")
	float f0 = 0.0
	int i = 0
	While i < 3
		float f1 = 0.15
		float speed = RideSpeed * 0.7
		If i == 1
			f1 = 0.4
			speed = RideSpeed * 0.9
		ElseIf i == 2
			f1 = 1.0
			speed = RideSpeed * 1.1
		EndIf
		Platform.TranslateTo(cx + (ex - cx) * f1, cy + (ey - cy) * f1, cz + (ez - cz) * f1, 0.0, 0.0, a, speed)
		If Trolley                        ; over him on the cable, the same run
			float rx = CaughtMarker.GetPositionX() + (EndMarker.GetPositionX() - CaughtMarker.GetPositionX()) * f1
			float ry = CaughtMarker.GetPositionY() + (EndMarker.GetPositionY() - CaughtMarker.GetPositionY()) * f1
			float rz = cz + (ez - cz) * f1 + Harness
			Trolley.TranslateTo(rx, ry, rz, 0.0, 0.0, Trolley.GetAngleZ(), speed)
		EndIf
		FollowFor(player, pathLen * (f1 - f0) / speed - 0.05)   ; the next stretch starts just before this one ends: never a stop
		f0 = f1
		i += 1
	EndWhile
	; Into the berm: stopped short.
	Platform.TranslateTo(ex, ey, ez - 12.0, 0.0, 0.0, a, 300.0)
	FollowFor(player, 0.1)
	Platform.TranslateTo(ex, ey, ez, 0.0, 0.0, a, 150.0)
	FollowFor(player, 0.2)
	TracePlatform("berm")
	FollowFor(player, 0.8)
	If Risers
		Risers.Disable()                  ; unhooked, before he can walk off
	EndIf

	controls.EnableMovement(true)
	controls.Delete()
	controls = None
	Grade()
	Utility.Wait(3.0)
	While player.GetDistance(Platform) < 120.0
		Utility.Wait(1.0)                ; until he's off it
	EndWhile
	TracePlatform("off")
	Platform.StopTranslation()
	Platform.MoveTo(StartMarker)
	ParkTrolley()
	Enable()
	doorState = 0
EndFunction

Function FollowFor(Actor player, float seconds)
	{Waits, keeping the risers on his shoulders. The platform carries him in small slips and
	catch-ups, so risers sliding on a path of their own came off his shoulders and back; moved
	onto him every frame (MoveTo in a tight loop) they shook, and the busy script made the game
	hitch and drop him off the platform (both tested 2026-11-30). So they chase him: every
	ChaseStep seconds, slid toward where he'll be a step on (where he is, plus how he's been
	moving), arriving as the next step starts; a few calls a step, and smooth between.}
	; The work first, then the wait, cut to what's left: the script's own calls take time, and
	; done after the wait they ran past the deadline, so the platform finished its stretch and
	; stood still before the next began, and he fell off (tested 2026-11-30).
	float now = Utility.GetCurrentRealTime()
	float until = now + seconds
	float lastT = -1.0
	float lx = 0.0
	float ly = 0.0
	While now < until
		If Risers && Risers.IsEnabled() && until - now > 0.08
			float px = player.GetPositionX()
			float py = player.GetPositionY()
			float pz = player.GetPositionZ()
			float t = Utility.GetCurrentRealTime()
			If lastT > 0.0 && t - lastT > 0.01
				float tx = px + (px - lx) / (t - lastT) * ChaseStep
				float ty = py + (py - ly) / (t - lastT) * ChaseStep
				float tz = pz + Harness
				float dx = tx - Risers.GetPositionX()
				float dy = ty - Risers.GetPositionY()
				float dz = tz - Risers.GetPositionZ()
				float speed = Math.Sqrt(dx * dx + dy * dy + dz * dz) / ChaseStep
				If speed > 1.0
					Risers.TranslateTo(tx, ty, tz, 0.0, 0.0, Risers.GetAngleZ(), speed)
				EndIf
			EndIf
			lx = px
			ly = py
			lastT = t
		EndIf
		now = Utility.GetCurrentRealTime()
		float step = ChaseStep
		If until - now < step
			step = until - now
		EndIf
		If step > 0.0
			Utility.Wait(step)
		EndIf
		now = Utility.GetCurrentRealTime()
	EndWhile
EndFunction

Function ParkTrolley()
	{The trolley back by the anchor, the risers put away, for the next man.}
	If Risers
		Risers.StopTranslation()
		Risers.Disable()
	EndIf
	If Trolley
		Trolley.StopTranslation()
		Trolley.MoveToMyEditorLocation()
	EndIf
EndFunction

bool Function LightsOut()
	{22:00 to 06:00 the black hats are asleep in the jump school (esp_blackhat_night.py).}
	float t = Utility.GetCurrentGameTime()
	float h = (t - Math.Floor(t)) * 24.0
	Return h >= 22.0 || h < 6.0
EndFunction
