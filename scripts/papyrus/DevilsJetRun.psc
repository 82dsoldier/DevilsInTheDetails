Scriptname DevilsJetRun extends Actor
{Skeeter's night walk ("The Leak"), the red herring: at 23:00 he sneaks out to a gap in the north
fence, which looks like signalling. It's a Jet buy: a dealer waits on the other side while he's
there, and is gone after. Once the quest's on, Nate seeing the two of them there is stage 35
(talking to the dealer is too); Skeeter owns up after that.

The game never sent OnPackageStart or OnPackageEnd to the recruits (2026-12-08: DevilsAIWatch
logged an hour of package changes and not one event), so this checks his package every few
seconds instead.}

Package Property FencePackage Auto Const Mandatory
ObjectReference Property Dealer Auto Const Mandatory
Quest Property Leak Auto Const Mandatory
int Property StageStarted = 10 Auto Const
int Property StageSeen = 35 Auto Const
float Property SeenWithin = 1500.0 Auto Const
float Property Every = 5.0 Auto Const

Event OnInit()
	StartTimer(Every)
EndEvent

Event OnLoad()
	StartTimer(Every)
EndEvent

Event OnTimer(int aiTimerID)
	bool out = GetCurrentPackage() == FencePackage
	If out && Dealer.IsDisabled()
		Dealer.Enable()
		Debug.Trace("DevilsJetRun: Skeeter's off to the fence; the dealer's there")
	ElseIf !out && !Dealer.IsDisabled()
		Dealer.Disable()
		Debug.Trace("DevilsJetRun: Skeeter's back; the dealer's gone")
	EndIf
	If out && Leak.GetStageDone(StageStarted) && !Leak.GetStageDone(StageSeen) && Is3DLoaded() && GetDistance(Dealer) < 400.0
		Actor player = Game.GetPlayer()
		If player.GetDistance(Dealer) < SeenWithin && player.HasDetectionLOS(Dealer)
			Leak.SetStage(StageSeen)
			Debug.Trace("DevilsJetRun: Nate saw the deal")
		EndIf
	EndIf
	StartTimer(Every)
EndEvent
