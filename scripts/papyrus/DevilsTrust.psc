Scriptname DevilsTrust extends Quest
{The Devils' trust (the author, 2026-11-30): the count of tasks done for them toward the settlement,
shown as an objective, "Earn the Devils' trust (1/3)". Each task counts once: call Earn with its
number. Any three of the four open the settlement (DevilsTrustGoal), so a player who hates one of
them can skip it.
  0  jump school: off the 34-foot tower ("officially airborne")
  1  the recruits
  2  the leak
  3  the breach in the perimeter fence}

GlobalVariable Property Trust Auto Const Mandatory
{DevilsTrustCount: how many tasks are done.}
GlobalVariable Property TrustGoal Auto Const Mandatory
{DevilsTrustGoal: how many open the settlement.}
Quest Property Recruiting Auto Const
{"All the Way", to count jump school in a save where the tower was passed before this existed.}
int Property StageTowerDone = 30 Auto Const
int Property StageStarted = 10 Auto Const
int Property StageTrusted = 100 Auto Const
int Property ObjectiveTrust = 10 Auto Const

bool[] earned

Event OnInit()
	earned = new bool[8]
	If Recruiting && Recruiting.GetStageDone(StageTowerDone)
		Earn(0, "")
	EndIf
EndEvent

Function Earn(int which, string news)
	{Counts task `which` once; `news` (if any) is shown first.}
	If !earned
		earned = new bool[8]
	EndIf
	If which < 0 || which >= earned.Length || earned[which]
		Return
	EndIf
	earned[which] = true
	If news != ""
		Debug.Notification(news)
	EndIf
	Trust.Mod(1)
	UpdateCurrentInstanceGlobal(Trust)
	UpdateCurrentInstanceGlobal(TrustGoal)
	Debug.Trace("DevilsTrust: task " + which + " counted, " + Trust.GetValueInt() + " of " + TrustGoal.GetValueInt())
	If !GetStageDone(StageStarted)
		SetStage(StageStarted)
	EndIf
	If Trust.GetValueInt() >= TrustGoal.GetValueInt()
		SetObjectiveCompleted(ObjectiveTrust)
		If !GetStageDone(StageTrusted)
			SetStage(StageTrusted)
		EndIf
	Else
		; The objective's (n/3) is filled in when it's shown: hide it and show it again, or it
		; keeps the old count (the author, 2026-12-03: the fence counted, the objective still said 1/3).
		If IsObjectiveDisplayed(ObjectiveTrust)
			SetObjectiveDisplayed(ObjectiveTrust, false)
		EndIf
		SetObjectiveDisplayed(ObjectiveTrust, true, true)
	EndIf
EndFunction
