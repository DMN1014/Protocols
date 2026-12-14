import random

class TriggerRecording:
    def __init__(self, tc):
        self.triggers = []
        self.result = tc.Current

    def Add(self, code):
        self.triggers.append(code)

    def Complete(self):
        self.result.Annotations.SetIntegers("sstTriggers", self.triggers)

class UpDownAlgorithm:
    def __init__(self, tc, stepsize, initialDelay):
        self.Log = tc.Log
        self.lowerLimit = int(tc.StopSignalLowDelayLimit)
        self.highLimit = int(tc.StopSignalHighDelayLimit)
        self.delay = initialDelay
        self.stopSignalDelay = []
        self.stepsize = stepsize

    def Complete(self, result):
        result.Annotations.SetIntegers("sstStopSignalDelays", self.stopSignalDelay)
        result.Annotations.SetInteger("sstLastStopSignalDelay", self.stopSignalDelay[-1])
        self.Log.Debug("Stop Signal Delays [ {delays} ]", self.stopSignalDelay)

    def Iterate(self, answer):
        if answer:
            self.delay = int(self.delay + self.stepsize) if self.delay + self.stepsize < self.highLimit else self.highLimit
        else:
            self.delay = int(self.delay - self.stepsize) if self.delay - self.stepsize > self.lowerLimit else self.lowerLimit
        
        self.stopSignalDelay.append(self.delay)

class StopSignalTask:
    def __init__(self, tc, algorithm, feedback, triggers):
        self.Log = tc.Log
        self.feedback = feedback
        self.display = tc.Instruments.ImageDisplay
        self.sound = tc.Instruments.SoundPlayer
        self.waveformTlk = tc.Waveforms
        
        self.triggerGenerator = tc.Instruments.TriggerGenerator
        self.triggerTlk = tc.Triggers
        self.triggers = triggers

        self.response = tc.Instruments.Button
        self.images = tc.Assets.StopSignalImages
        self.algorithm = algorithm
        self.feedbackTime = tc.StopSignalFeedbackTime
        self.responseTimeout = tc.StopSignalResponseTimeout
        self.feedbackDelay = tc.StopSignalFeedbackDelay
        self.Fiducials = tc.ExperimentalSetup != "JOYSTICK"
                   
        self.goSignals = [] # 0: left, 1: right
        self.answer = []
        self.time = []
        
        self.result = tc.Current
            
        self.Log.Information("Stop Signal Task [ CREATED ]")
    
    def Complete(self):
        self.result.Annotations.SetIntegers("sstGoSignals", self.goSignals)
        self.result.Annotations.SetBools("sstAnswer", self.answer)
        self.result.Annotations.SetIntegers("sstTime", self.time)
        self.algorithm.Complete(self.result)
        self.Log.Information("Stop Signal Task [ SAVED ]")

    def Go(self):
        self.response.Reset()
        self.signal = random.randint(0,1)
        self.goSignals.append(self.signal)


        self.triggerGenerator.GenerateTriggerSequence("port2", self.triggerTlk.Sequence()
            .Add(self.triggerTlk.CreateTrigger(5).Interface(1).TriggerOut()))
        
        self.triggers.Add(1 if self.signal == 0 else 2)
        
        if self.signal == 0:
            self.display.Display(self.images.Left, self.Fiducials)
        else:
            self.display.Display(self.images.Right, self.Fiducials)                      
       
        self.Log.Information("STOP-SIGNAL TESTING DELAY [ Delay: {delay} ]".format(delay = self.algorithm.delay))

        return self.algorithm.delay
        
    def Stop(self):
        stopTone = self.waveformTlk.Sin(1, 500, 0, int(0.25*44100), 44100).SetChannel(3)
        self.sound.Play(stopTone)
        #if self.signal == 0:
        #    self.display.Display(self.images.StopLeft)
        #else:
        #    self.display.Display(self.images.StopRight)    

        return self.responseTimeout - self.algorithm.delay
            
    def Feedback(self):
        if self.response.GetLatched() != "none":
            self.answer.append(False)
            self.time.append(int(self.response.ReactionTime))
        else:           
            self.answer.append(True)
            self.time.append(int(-1))

        self.algorithm.Iterate(self.answer[-1])
        self.triggers.Add(3 if self.answer[-1] else 4)

        self.Log.Information("STOP-SIGNAL RESPONSE [ Correct: {answer}, sstDelay: {stopSignalDelay} ]", 
                        self.answer[-1], 
                        self.algorithm.stopSignalDelay[-1], 
                        self.algorithm.delay)

        self.triggerGenerator.GenerateTriggerSequence("port2", self.triggerTlk.Sequence()
            .Add(self.triggerTlk.CreateTrigger(5).Interface(1).TriggerOut()))
        
        self.feedback.StopFeedback(self.answer[-1])

        return self.feedbackTime

class GoSignalTask:
    def __init__(self, tc, feedback, triggers):   
        self.Log = tc.Log    
        self.feedback = feedback
        self.tc = tc
        self.display = tc.Instruments.ImageDisplay

        self.triggerGenerator = tc.Instruments.TriggerGenerator
        self.triggerTlk = tc.Triggers
        self.triggers = triggers

        self.response = tc.Instruments.Button
        self.images = tc.Assets.StopSignalImages

        self.goDelay = tc.StopSignalHighDelayLimit
        self.goSignals = [] # 0: left, 1: right
        self.answer = []
        self.time = []
        
        self.feedbackTime = tc.StopSignalFeedbackTime
        self.responseTimeout = tc.StopSignalResponseTimeout
        self.feedbackDelay = tc.StopSignalFeedbackDelay
        
        self.result = tc.Current
        self.Fiducials = tc.ExperimentalSetup != "JOYSTICK"
            
        self.Log.Information("Go Signal Task Created")
        
    def Complete(self):
        self.result.Annotations.SetIntegers("gtSignals", self.goSignals)
        self.result.Annotations.SetBools("gtAnswer", self.answer)
        self.result.Annotations.SetNumbers("gtTime", self.time)
    
    def Go(self):
        self.response.Reset()        
        self.signal = random.randint(0,1)
        self.goSignals.append(self.signal)
               
        self.triggerGenerator.GenerateTriggerSequence("port2", self.triggerTlk.Sequence()
            .Add(self.triggerTlk.CreateTrigger(5).Interface(1).TriggerOut()))
        
        self.triggers.Add(5 if self.signal == 0 else 6)

        if self.signal == 0:
            self.display.Display(self.images.Left, self.Fiducials)
        else:
            self.display.Display(self.images.Right, self.Fiducials)                      
       
        return self.responseTimeout
                  
    def Feedback(self):
        button = self.response.GetLatched()
        self.time.append(self.response.ReactionTime)
        
        if button == "none":
            self.answer.append(False)
            self.triggers.Add(7)
        else:         
            self.answer.append(button == "left" if self.signal == 0 else button == "right")
            self.triggers.Add(8 if self.answer[-1] else 9)
                        
        self.Log.Information("GO RESPONSE [ Button: {button}, Signal: {signal}, Correct: {answer}, Time: {time}]", 
                         button, 
                         "left" if self.signal == 0 else "right", 
                         self.answer[-1],
                         self.time[-1])

        self.triggerGenerator.GenerateTriggerSequence("port2", self.triggerTlk.Sequence()
            .Add(self.triggerTlk.CreateTrigger(5).Interface(1).TriggerOut()))
        
        self.feedback.GoFeedback(self.answer[-1], self.time[-1])

        return self.feedbackTime
 
class TaskFeedback:
    def __init__(self, tc):
        self.images = tc.Assets.StopSignalImages
        self.display = tc.Instruments.ImageDisplay

    def GoFeedback(self, answer, time):
        if answer:
            self.display.Display(self.images.Correct, True)
        else:
            self.display.Display(self.images.Wrong, True)

    def StopFeedback(self, answer):
        if answer:
            self.display.Display(self.images.Correct, True)
        else:
            self.display.Display(self.images.Wrong, True)

class CognitiveTask:
    def __init__(self, tc):
        self.tc = tc        

    def Initialize(self, stepsize, initialDelay):
        self.Triggers = TriggerRecording(self.tc)
        self.Feedback = TaskFeedback(self.tc)
        self.StopTask = StopSignalTask(self.tc, UpDownAlgorithm(self.tc, stepsize, initialDelay), self.Feedback, self.Triggers)
        self.GoTask = GoSignalTask(self.tc, self.Feedback, self.Triggers)        
        return True

    def Complete(self):
        self.StopTask.Complete()
        self.GoTask.Complete()    
        self.Triggers.Complete()    
        return True
    
    def Stimulate(self):
        tc = self.tc
        display = tc.Instruments.ImageDisplay
        
        
        if tc.StimulusName == "STOP":
            tc.Scheduler.Run(tc.Scheduler.Create()
                        .Add(tc.StopSignalFixationDelay, lambda: display.Display(tc.Assets.StopSignalImages.FixationCross))
                        .Add(lambda: self.StopTask.Go())
                        .Add(lambda: self.StopTask.Stop())
                        .Add(tc.StopSignalFeedbackDelay, lambda: display.Display(tc.Assets.StopSignalImages.FixationCross))
                        .Add(lambda: self.StopTask.Feedback()))
            
        elif tc.StimulusName == "GO":
            tc.Scheduler.Run(tc.Scheduler.Create()
                        .Add(tc.StopSignalFixationDelay, lambda: display.Display(tc.Assets.StopSignalImages.FixationCross))
                        .Add(lambda: self.GoTask.Go())
                        .Add(tc.StopSignalFeedbackDelay, lambda: display.Display(tc.Assets.StopSignalImages.FixationCross))
                        .Add(lambda: self.GoTask.Feedback()))
        else:
            tc.Log.Error("Unknown stimulus: {name}".format(name = tc.StimulusName))

        return True

def CreateTask(tc):
    return CognitiveTask(tc)

def SSTManualSetup(tc):
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.PlaceEEGCap, True)
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.FindCz, True)
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.OpenNIC2, True)
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.GelInElectrodes, True)
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.StartEEG, True)
    tc.Instruments.ImageDisplay.Display(tc.Assets.SSTsetupQuestionnaireImages.StopEEG, True)
    return True

def CalculateRT(tc):
    gtTime = tc.StopSignalTask.Annotations.gtTime
    gtAnswer = tc.StopSignalTask.Annotations.gtAnswer
    rt = [time for time, answer in zip(gtTime, gtAnswer) if answer]
    return int(sum(rt) / len(rt) if rt else 0)

def CalculateSSD(tc):
    ssd = tc.StopSignalTask.Annotations.sstStopSignalDelays
    return int(sum(ssd) / len(ssd) if ssd else 0)

def CalculateSSRT(tc):
    return CalculateRT(tc) - CalculateSSD(tc)