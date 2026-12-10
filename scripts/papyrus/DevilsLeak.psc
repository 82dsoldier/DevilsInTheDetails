Scriptname DevilsLeak extends Quest
{"The Leak" (the author, 2026-12-04): somebody in Brannock's recruiting line is a raider scout,
counting the caravans to the DRMO. Brannock asks Nate to find him: yes is stage 10, no is stage 5
(he asks again). The clues are stages; any two are proof, and Brannock takes an accusation only
with proof:
  20  Kessler's story: he knows the caravan days (his answer to "Why join the Devils?")
  30  Kessler's caravan schedule (DevilsLeakNote) or the flare (DevilsLeakLocker), from his footlocker
  40  the note at the dead drop (part two: the night walks)
Accusing him with proof is stage 50; handing him over, 60, completes it (trust task 2), and he's
gone once Nate isn't looking.

Or Nate turns him (the author, 2026-12-10), for the same trust:
  55  Brannock agrees: put the fear in Kessler
  65  Kessler agrees to carry a false schedule (DevilsLeakDrop: the night's walk to the mailbox)
  70  it's in the mailbox (he walked it, or the night passed)
  75  08:00 after: the Devils and an empty caravan are out on the gate road
  80  Nate's there: the raiders come
  85  the raiders are dead
  90  Brannock's told: complete. Kessler stays in the line, and the Devils own him.}

GlobalVariable Property Proof Auto Const Mandatory
{DevilsLeakProof: how many clues Nate has. Brannock's dialogue checks it.}
int Property ProofNeeded = 2 Auto Const
DevilsTrust Property Trust Auto Const Mandatory
Book Property Schedule Auto Const Mandatory
{Kessler's caravan schedule: picked up before the quest started, it counts when it starts.}
ObjectReference Property Locker Auto Const Mandatory
{Kessler's footlocker.}
Ammo Property Flare Auto Const Mandatory
{The flare in it: the same, if it's gone from there and Nate has one.}
ReferenceAlias Property Scout Auto Const Mandatory
{Tom Kessler.}
int Property StageDeclined = 5 Auto Const
int Property StageStarted = 10 Auto Const
int Property StageStory = 20 Auto Const
int Property StageSchedule = 30 Auto Const
int Property StageDrop = 40 Auto Const
int Property StageAccused = 50 Auto Const
int Property StageHandedOver = 60 Auto Const
int Property ObjectiveFind = 10 Auto Const
int Property ObjectiveTell = 20 Auto Const
float Property GoneDistance = 4000.0 Auto Const
{He goes once Nate is this far off, or can't see him.}

int Property StageAgreed = 65 Auto Const
int Property StageDropped = 70 Auto Const
int Property StageReady = 75 Auto Const
int Property StageSprung = 80 Auto Const
int Property StageWon = 85 Auto Const
int Property StageTurnedDone = 90 Auto Const
int Property ObjectiveWait = 40 Auto Const
int Property ObjectiveMeet = 50 Auto Const
int Property ObjectiveReport = 60 Auto Const
ObjectReference Property Mailbox Auto Const Mandatory
Book Property FalseNote Auto Const Mandatory
ObjectReference Property Party Auto Const Mandatory
{Enable parent of the ambush: the Devils, the brahmin, the crates.}
Actor[] Property Troopers Auto Const Mandatory
ObjectReference Property AmbushMarker Auto Const Mandatory
ReferenceAlias Property Ambush Auto Const Mandatory
{The ambush objective's target; forced, as a save from before it existed has it empty.}
ObjectReference[] Property RaiderMarkers Auto Const Mandatory
ActorBase[] Property Raiders Auto Const Mandatory
float Property MeetDistance = 900.0 Auto Const
float Property FledDistance = 15000.0 Auto Const
{Nate this far off during the fight: the Devils finish it without him.}
int Property UnseenChecks = 5 Auto Const
{A raider out of everyone's sight this many checks running (3 seconds each) goes back to his marker.}
float Property Arrived = 1500.0 Auto Const
{Unless he's this close to the caravan.}
float Property DropBy = 4.0 Auto Const
float Property ReadyAt = 8.0 Auto Const

int TimerGone = 0 Const
int TimerSpring = 1 Const
int TimerFight = 2 Const
int TimerParty = 3 Const
int TimerDrop = 10 Const
int TimerReady = 11 Const
Actor[] attackers
int[] unseen

Event OnStageSet(int auiStageID, int auiItemID)
	If auiStageID == StageStarted
		Actor nate = Game.GetPlayer()
		If nate.GetItemCount(Schedule) > 0 || (Locker.GetItemCount(Flare) == 0 && nate.GetItemCount(Flare) > 0)
			SetStage(StageSchedule)
		EndIf
	ElseIf auiStageID == StageStory
		Clue("Kessler knows the caravan days. How would a farmhand know that?")
	ElseIf auiStageID == StageSchedule
		Clue("Kessler's footlocker: a raider's flare, and a caravan schedule in his hand.")
	ElseIf auiStageID == StageDrop
		Clue("Kessler's note at the drop: the next caravan.")
	ElseIf auiStageID == StageHandedOver
		SetObjectiveCompleted(ObjectiveTell)
		Utility.Wait(2.0)
		Trust.Earn(2, "The Devils noticed.")
		StartTimer(5.0, TimerGone)
	ElseIf auiStageID == StageAgreed
		; He walks it at 02:00 (DevilsLeakDrop). If Nate sleeps or waits through that, it's done by 04:00.
		float h = HoursUntil(DropBy)
		If h <= 2.0
			h += 24.0		; too late tonight
		EndIf
		StartTimerGameTime(h, TimerDrop)
	ElseIf auiStageID == StageDropped
		CancelTimerGameTime(TimerDrop)
		Mailbox.AddItem(FalseNote)
		StartTimerGameTime(HoursUntil(ReadyAt), TimerReady)
		Debug.Notification("Kessler's false schedule is in the mailbox.")
	ElseIf auiStageID == StageReady
		Mailbox.RemoveItem(FalseNote)
		Party.Enable()
		Ambush.ForceRefTo(AmbushMarker)
		SetObjectiveCompleted(ObjectiveWait)
		SetObjectiveDisplayed(ObjectiveMeet)
		RegisterForDistanceLessThanEvent(Game.GetPlayer(), AmbushMarker, MeetDistance)
	ElseIf auiStageID == StageSprung
		Debug.Notification("The Devils are in place. Get ready.")
		StartTimer(10.0, TimerSpring)
	ElseIf auiStageID == StageWon
		SetObjectiveCompleted(ObjectiveMeet)
		SetObjectiveDisplayed(ObjectiveReport)
		StartTimer(10.0, TimerParty)
	ElseIf auiStageID == StageTurnedDone
		Utility.Wait(2.0)
		Trust.Earn(2, "The Devils noticed.")
	EndIf
EndEvent

float Function HoursUntil(float hour)
	{Game hours from now to the next time it's `hour` o'clock.}
	float t = Utility.GetCurrentGameTime()
	float h = hour - (t - Math.Floor(t)) * 24.0
	If h <= 0.0
		h += 24.0
	EndIf
	Return h
EndFunction

Event OnTimerGameTime(int aiTimerID)
	If aiTimerID == TimerDrop && !GetStageDone(StageDropped)
		Debug.Trace("DevilsLeak: the night passed; the false schedule's in")
		SetStage(StageDropped)
	ElseIf aiTimerID == TimerReady && !GetStageDone(StageReady)
		SetStage(StageReady)
	EndIf
EndEvent

Event OnDistanceLessThan(ObjectReference akObj1, ObjectReference akObj2, float afDistance)
	If GetStageDone(StageReady) && !GetStageDone(StageSprung)
		UnregisterForDistanceEvents(akObj1, akObj2)
		SetStage(StageSprung)
	EndIf
EndEvent

Function Spring()
	{The raiders, up the gate road, in plain sight: started out of sight, they stay there (2026-12-10).}
	int i = 0
	While i < Troopers.Length
		Troopers[i].IgnoreFriendlyHits(true)		; a stray round of Nate's doesn't start a war
		i += 1
	EndWhile
	attackers = new Actor[0]
	i = 0
	While i < RaiderMarkers.Length
		Actor a = RaiderMarkers[i].PlaceActorAtMe(Raiders[i % Raiders.Length])
		If a
			attackers.Add(a)
		EndIf
		i += 1
	EndWhile
	Debug.Trace("DevilsLeak: ambush, " + attackers.Length + " raiders")
	Debug.Notification("Raiders, coming up the gate road!")
	Fight()
EndFunction

Function Fight()
	{Every few seconds: raiders and Devils kept at it, till the raiders are dead or Nate's left.}
	Actor player = Game.GetPlayer()
	bool fled = player.GetWorldSpace() != AmbushMarker.GetWorldSpace() || player.GetDistance(AmbushMarker) > FledDistance
	Actor target = None
	If !unseen || unseen.Length != attackers.Length
		unseen = new int[attackers.Length]
	EndIf
	int i = 0
	While i < attackers.Length
		Actor a = attackers[i]
		If a && !a.IsDead()
			If fled
				a.Disable()
				a.Delete()
			Else
				target = a
				If Seen(a, player)
					unseen[i] = 0
				Else
					unseen[i] = unseen[i] + 1
					If unseen[i] >= UnseenChecks
						unseen[i] = 0
						Debug.Trace("DevilsLeak: raider " + i + " stuck " + a.GetDistance(AmbushMarker) + " from the caravan; back to his marker")
						a.StopCombat()
						a.MoveTo(RaiderMarkers[i % RaiderMarkers.Length])
					EndIf
				EndIf
				If !a.IsInCombat()
					If i % 2 == 0
						a.StartCombat(player)
					Else
						a.StartCombat(Troopers[i % Troopers.Length])
					EndIf
				EndIf
			EndIf
		EndIf
		i += 1
	EndWhile
	If !target
		Debug.Trace("DevilsLeak: ambush over, Nate left: " + fled)
		SetStage(StageWon)
		Return
	EndIf
	i = 0
	While i < Troopers.Length
		If !Troopers[i].IsInCombat()
			Troopers[i].StartCombat(target)
		EndIf
		i += 1
	EndWhile
	StartTimer(3.0, TimerFight)
EndFunction

bool Function Seen(Actor a, Actor player)
	{Is this raider in the fight: near the caravan, or in sight of Nate or a Devil?}
	If a.GetDistance(AmbushMarker) <= Arrived || player.HasDetectionLOS(a) || a.HasDetectionLOS(player)
		Return true
	EndIf
	int i = 0
	While i < Troopers.Length
		If a.HasDetectionLOS(Troopers[i])
			Return true
		EndIf
		i += 1
	EndWhile
	Return false
EndFunction

Function Clue(string news)
	If !GetStageDone(StageStarted)
		Return
	EndIf
	Proof.Mod(1)
	Debug.Notification(news)
	Debug.Trace("DevilsLeak: clue, " + Proof.GetValueInt() + " of " + ProofNeeded)
	If Proof.GetValueInt() >= ProofNeeded && !IsObjectiveDisplayed(ObjectiveTell)
		SetObjectiveCompleted(ObjectiveFind)
		SetObjectiveDisplayed(ObjectiveTell)
	EndIf
EndFunction

Event OnTimer(int aiTimerID)
	If aiTimerID == TimerSpring
		Spring()
		Return
	ElseIf aiTimerID == TimerFight
		Fight()
		Return
	ElseIf aiTimerID == TimerParty
		; The Devils pack up once Nate's well away.
		Actor nate = Game.GetPlayer()
		If nate.GetWorldSpace() != AmbushMarker.GetWorldSpace() || nate.GetDistance(AmbushMarker) > 8000.0
			Party.Disable()
		Else
			StartTimer(10.0, TimerParty)
		EndIf
		Return
	EndIf
	; Kessler goes off-screen: nobody says how.
	Actor tom = Scout.GetActorRef()
	If !tom || tom.IsDisabled()
		Return
	EndIf
	Actor player = Game.GetPlayer()
	If !tom.Is3DLoaded() || player.GetDistance(tom) > GoneDistance || !player.HasDetectionLOS(tom)
		tom.Disable()
		Debug.Trace("DevilsLeak: Kessler's gone")
	Else
		StartTimer(5.0, TimerGone)
	EndIf
EndEvent
