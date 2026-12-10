Scriptname DevilsDrive extends Quest
{The recruiting drive (the author, 2026-11-23 and 2026-12-10). Brannock wants bodies: yes is stage 10,
no is stage 5. From 10 Nate has a perk that puts "Recruit" on ordinary people.

Who (the author, 2026-12-10): nameless settlers of Nate's and nameless Goodneighbor drifters, and nobody
else: nobody unique (Preston's people, companions, the farm families), no vendors, nobody in Diamond
City. Not while they're running a shop, on a supply line or in another quest. A settler leaves the
settlement for good, so the game asks first.

The trip: he walks off toward Hanscom, and once Nate can't see him he's put away. A day later he comes in
from the gate and walks to Brannock's line if Nate's at Hanscom to see it, or is just there if not.

Part one: whoever's asked says yes, and MaxRecruits is 1. Still to come: yes, no and "tell me more", the
two pitches, all five, the trust (task 1) and what they do afterwards.
  20  the first recruit's on the way
  30  he's in the line}

Perk Property RecruitPerk Auto Const Mandatory
Message Property ConfirmSettler Auto Const Mandatory
{"This settler will leave for good": 0 is yes.}
WorkshopParentScript Property WorkshopParent Auto Const Mandatory
Keyword Property WorkshopAllowMove Auto Const Mandatory
Keyword Property WorkshopTrouble Auto Const Mandatory
{WorkshopRE01NPCs: the Minutemen's settlement quests put it on the settlers in them.}
Faction Property WorkshopNPCFaction Auto Const Mandatory
Faction Property GoodneighborFaction Auto Const Mandatory
Faction[] Property BusyFactions Auto Const Mandatory
{Captives, and settlers whose settlement's in trouble.}
ReferenceAlias[] Property Leaving Auto Const Mandatory
{One each: its package walks him toward Hanscom's gate.}
ReferenceAlias[] Property InLine Auto Const Mandatory
{One each: its package walks him to his spot in the line and keeps him there.}
ObjectReference[] Property Spots Auto Const Mandatory
ObjectReference Property GateMarker Auto Const Mandatory
int Property MaxRecruits = 1 Auto Const
float Property TripDays = 1.0 Auto Const
float Property GoneDistance = 3000.0 Auto Const
float Property GateDistance = 3000.0 Auto Const
{Nate this close to the gate marker: wait, or he'd see them appear.}
float Property Reach = 200.0 Auto Const
int Property StuckChecks = 12 Auto Const
{Checks (5 seconds each) without getting nearer before he's put at his spot.}
int Property StageAsked = 10 Auto Const
int Property StageOnTheWay = 20 Auto Const
int Property StageArrived = 30 Auto Const
int Property ObjectiveFind = 10 Auto Const
int Property ObjectiveWait = 20 Auto Const

int TimerWatch = 1 Const
int TimerTrip = 10 Const		; plus the slot
int Free = 0 Const
int Going = 1 Const
int Away = 2 Const
int Walking = 3 Const
int Here = 4 Const
int[] states
float[] nearest
int[] stuck

Event OnStageSet(int auiStageID, int auiItemID)
	If auiStageID == StageAsked
		Game.GetPlayer().AddPerk(RecruitPerk)
	EndIf
EndEvent

Function Ask(Actor who)
	{The Recruit button.}
	If !who || !GetStageDone(StageAsked)
		Return
	EndIf
	If !states
		states = new int[Leaving.Length]
		nearest = new float[Leaving.Length]
		stuck = new int[Leaving.Length]
	EndIf
	int slot = states.Find(Free)
	If slot < 0 || Taken() >= MaxRecruits
		Debug.Notification("Brannock has enough recruits for now.")
		Return
	EndIf
	string no = WhyNot(who)
	If no != ""
		Debug.Trace("DevilsDrive: " + who + " can't: " + no)
		Debug.Notification(no)
		Return
	EndIf
	WorkshopNPCScript settler = who as WorkshopNPCScript
	bool settled = settler && settler.GetWorkshopID() >= 0
	If settled
		If ConfirmSettler.Show() != 0
			Return
		EndIf
	EndIf
	; Claimed before the workshop's slow calls, so a second press can't take him twice.
	states[slot] = Going
	Leaving[slot].ForceRefTo(who)
	If settled
		WorkshopParent.RemoveActorFromWorkshopPUBLIC(settler)
	EndIf
	If settler
		settler.SetCommandable(false)
		settler.SetAllowCaravan(false)
		settler.SetAllowMove(false)
	EndIf
	who.EvaluatePackage()
	Debug.Trace("DevilsDrive: " + who + " recruited, slot " + slot + ", a settler: " + settled)
	Debug.Notification("They're in. It's about a day's walk to Hanscom.")
	If Taken() >= MaxRecruits
		Game.GetPlayer().RemovePerk(RecruitPerk)
	EndIf
	If !GetStageDone(StageOnTheWay)
		SetStage(StageOnTheWay)
		SetObjectiveCompleted(ObjectiveFind)
		SetObjectiveDisplayed(ObjectiveWait)
	EndIf
	StartTimer(5.0, TimerWatch)
EndFunction

string Function WhyNot(Actor who)
	{Why this one can't be recruited, or "".}
	bool settler = who.IsInFaction(WorkshopNPCFaction) && who.HasKeyword(WorkshopAllowMove) && (who as WorkshopNPCScript)
	If who.GetActorBase().IsUnique() || who.IsChild() || !(settler || who.IsInFaction(GoodneighborFaction))
		Return "They're not the type Brannock's after."
	EndIf
	If Known(who)
		Return "They've already signed up."
	EndIf
	If who.IsDead() || who.IsInCombat() || who.IsBleedingOut() || who.IsHostileToActor(Game.GetPlayer())
		Return "This isn't the time."
	EndIf
	Package now = who.GetCurrentPackage()
	Quest owner = None
	If now
		owner = now.GetOwningQuest()
	EndIf
	If (owner && owner != (WorkshopParent as Quest)) || who.IsInScene() || who.HasKeyword(WorkshopTrouble)
		Debug.Trace("DevilsDrive: busy: package " + now + " of " + owner + ", in a scene " + who.IsInScene())
		Return "They've got something else going on right now."
	EndIf
	int i = 0
	While i < BusyFactions.Length
		If who.GetFactionRank(BusyFactions[i]) >= 0
			Return "They've got something else going on right now."
		EndIf
		i += 1
	EndWhile
	WorkshopNPCScript npc = who as WorkshopNPCScript
	If npc && npc.GetWorkshopID() >= 0
		If WorkshopParent.CaravanActorAliases.Find(npc) >= 0
			Return "They're on a supply line. Give them another job first."
		EndIf
		ObjectReference[] owned = WorkshopParent.GetWorkshop(npc.GetWorkshopID()).GetWorkshopOwnedObjects(npc)
		i = 0
		While i < owned.Length
			WorkshopObjectScript thing = owned[i] as WorkshopObjectScript
			If thing && thing.VendorType >= 0
				Return "They're running a shop. Give them another job first."
			EndIf
			i += 1
		EndWhile
	EndIf
	Return ""
EndFunction

bool Function Known(Actor who)
	int i = 0
	While i < Leaving.Length
		If Leaving[i].GetActorRef() == who || InLine[i].GetActorRef() == who
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

int Function Taken()
	int n = 0
	int i = 0
	While i < states.Length
		If states[i] != Free
			n += 1
		EndIf
		i += 1
	EndWhile
	Return n
EndFunction

Event OnTimer(int aiTimerID)
	If aiTimerID != TimerWatch
		Return
	EndIf
	bool more = false
	int i = 0
	While i < states.Length
		If states[i] == Going
			WatchGoing(i)
		ElseIf states[i] == Walking
			WatchWalking(i)
		EndIf
		more = more || states[i] == Going || states[i] == Walking
		i += 1
	EndWhile
	If more
		StartTimer(5.0, TimerWatch)
	EndIf
EndEvent

Function WatchGoing(int i)
	Actor a = Leaving[i].GetActorRef()
	Actor player = Game.GetPlayer()
	If !a || a.IsDead()
		Lost(i)
	ElseIf !a.Is3DLoaded() || (player.GetDistance(a) > GoneDistance && !player.HasDetectionLOS(a))
		a.Disable()
		states[i] = Away
		StartTimerGameTime(TripDays * 24.0, TimerTrip + i)
		Debug.Trace("DevilsDrive: slot " + i + " out of sight, on the way")
	EndIf
EndFunction

Event OnTimerGameTime(int aiTimerID)
	int i = aiTimerID - TimerTrip
	If i < 0 || i >= states.Length || states[i] != Away
		Return
	EndIf
	Actor a = Leaving[i].GetActorRef()
	If !a
		Lost(i)
		Return
	EndIf
	Actor player = Game.GetPlayer()
	bool watching = player.GetWorldSpace() == GateMarker.GetWorldSpace()
	If watching && player.GetDistance(GateMarker) < GateDistance
		StartTimerGameTime(0.25, aiTimerID)
		Return
	EndIf
	InLine[i].ForceRefTo(a)
	Leaving[i].Clear()
	If watching
		a.MoveTo(GateMarker)
		a.Enable()
		a.EvaluatePackage()
		nearest[i] = a.GetDistance(Spots[i])
		stuck[i] = 0
		states[i] = Walking
		Debug.Trace("DevilsDrive: slot " + i + " at the gate")
		Debug.Notification("Your recruit just came through the gate.")
		StartTimer(5.0, TimerWatch)
	Else
		a.MoveTo(Spots[i])
		a.Enable()
		a.EvaluatePackage()
		Arrived(i)
	EndIf
EndEvent

Function WatchWalking(int i)
	Actor a = InLine[i].GetActorRef()
	If !a || a.IsDead()
		Lost(i)
		Return
	EndIf
	Actor player = Game.GetPlayer()
	If player.GetWorldSpace() != GateMarker.GetWorldSpace()
		a.MoveTo(Spots[i])
		Arrived(i)
		Return
	EndIf
	float d = a.GetDistance(Spots[i])
	If d <= Reach
		Arrived(i)
		Return
	EndIf
	If d < nearest[i] - 50.0
		nearest[i] = d
		stuck[i] = 0
	Else
		stuck[i] = stuck[i] + 1
		If stuck[i] >= StuckChecks && (!a.Is3DLoaded() || !player.HasDetectionLOS(a))
			Debug.Trace("DevilsDrive: slot " + i + " stuck at " + a.GetPositionX() + ", " + a.GetPositionY() + ", " + d + " from the line; put there")
			a.MoveTo(Spots[i])
			Arrived(i)
		EndIf
	EndIf
EndFunction

Function Arrived(int i)
	states[i] = Here
	Debug.Trace("DevilsDrive: slot " + i + " in the line")
	Debug.Notification("Your recruit is in Brannock's line.")
	If !GetStageDone(StageArrived)
		SetStage(StageArrived)
		SetObjectiveCompleted(ObjectiveWait)
	EndIf
EndFunction

Function Lost(int i)
	{Dead on the way: the place is open again.}
	Debug.Trace("DevilsDrive: slot " + i + " lost")
	Debug.Notification("Your recruit didn't make it.")
	Leaving[i].Clear()
	InLine[i].Clear()
	states[i] = Free
	Game.GetPlayer().AddPerk(RecruitPerk)
EndFunction
