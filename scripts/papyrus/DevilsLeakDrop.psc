Scriptname DevilsLeakDrop extends Actor
{Tom Kessler's night walk ("The Leak"): at 02:00 he slips out of his cot to the mailbox in the alley
by the derelict past the jump school, his dead drop. Once Brannock's asked Nate to find the scout,
the first time he gets there he leaves a note naming the next caravan; taking it, or reading it, is
the third clue (stage 40, DevilsLeakNote). Follow him, or look after.

The game never sent OnPackageStart to the recruits (2026-12-08), so this checks his package every
few seconds. Out of the player's sight (no 3D) he isn't really walking, so the note goes in as soon
as he's on the drop package: it's there when the player looks later.

Turned (stage 65), his next walk is the false schedule's (stage 70; DevilsLeak puts it in the
mailbox). That's his last: Done stays 1 and he sleeps nights.}

Package Property DropPackage Auto Const Mandatory
ObjectReference Property Mailbox Auto Const Mandatory
Book Property DropNote Auto Const Mandatory
Quest Property Leak Auto Const Mandatory
int Property StageStarted = 10 Auto Const
int Property StageDrop = 40 Auto Const
int Property StageAgreed = 65 Auto Const
int Property StageFalseDrop = 70 Auto Const
float Property Reach = 300.0 Auto Const
{He's at the drop this close to the mailbox.}
float Property Every = 3.0 Auto Const
GlobalVariable Property Done Auto Const Mandatory
{DevilsKesslerDropDone: 1 once he's been to the drop tonight.}
float Property DropStart = 2.0 Auto Const
float Property DropEnd = 3.5 Auto Const
{The drop package's hours (02:00 for 90 minutes).}

Event OnInit()
	StartTimer(Every)
EndEvent

Event OnLoad()
	StartTimer(Every)
EndEvent

Event OnTimer(int aiTimerID)
	float t = Utility.GetCurrentGameTime()
	float h = (t - Math.Floor(t)) * 24.0
	If Leak.GetStageDone(StageFalseDrop)
		If Done.GetValue() == 0
			Done.SetValue(1)
			EvaluatePackage()
		EndIf
	ElseIf Done.GetValue() != 0 && (h < DropStart || h >= DropEnd)
		Done.SetValue(0)
	EndIf
	If GetCurrentPackage() == DropPackage
		If !Is3DLoaded() || GetDistance(Mailbox) <= Reach
			If Leak.GetStageDone(StageAgreed)
				If !Leak.GetStageDone(StageFalseDrop)
					Leak.SetStage(StageFalseDrop)
				EndIf
			ElseIf Leak.GetStageDone(StageStarted) && !Leak.GetStageDone(StageDrop) && Mailbox.GetItemCount(DropNote) == 0 && Game.GetPlayer().GetItemCount(DropNote) == 0
				Mailbox.AddItem(DropNote)
				Debug.Trace("DevilsLeakDrop: the note's in the mailbox")
			Else
				Debug.Trace("DevilsLeakDrop: at the drop, no note: quest asked " + Leak.GetStageDone(StageStarted) + ", drop found " + Leak.GetStageDone(StageDrop) + ", note in the box " + Mailbox.GetItemCount(DropNote) + ", Nate has " + Game.GetPlayer().GetItemCount(DropNote))
			EndIf
			Done.SetValue(1)
			EvaluatePackage()
			Debug.Trace("DevilsLeakDrop: done at the drop; back to his cot")
		Else
			Debug.Trace("DevilsLeakDrop: on the way, " + GetDistance(Mailbox) + " from the mailbox")
		EndIf
	EndIf
	StartTimer(Every)
EndEvent
