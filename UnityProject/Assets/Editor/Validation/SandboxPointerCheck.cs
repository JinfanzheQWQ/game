using System;
using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;
using TribeObserver;
namespace TribeObserver.EditorTools {
    [InitializeOnLoad]
    public static class SandboxPointerCheck {
        const string Key="TribeObserver.PointerCheck";
        static int frames;
        static SandboxPointerCheck(){if(SessionState.GetBool(Key,false))EditorApplication.update+=Tick;}
        public static void Run(){SessionState.SetBool(Key,true);EditorSceneManager.OpenScene("Assets/TribeObserver/Scenes/Wilderness.unity");EditorApplication.update-=Tick;EditorApplication.update+=Tick;EditorApplication.EnterPlaymode();}
        static void Tick(){
            if(!EditorApplication.isPlaying || ++frames<20)return;
            try {
                Canvas.ForceUpdateCanvases();var sim=UnityEngine.Object.FindObjectOfType<SandboxSimulation>();
                var lines=new List<string>();bool pass=true;
                foreach(var button in UnityEngine.Object.FindObjectsOfType<UnityEngine.UI.Button>()){
                    var r=(RectTransform)button.transform;
                    var e=new PointerEventData(EventSystem.current){position=RectTransformUtility.WorldToScreenPoint(null,r.TransformPoint(r.rect.center)),button=PointerEventData.InputButton.Left};
                    var hits=new List<RaycastResult>();EventSystem.current.RaycastAll(e,hits);
                    bool hit=hits.Count>0 && hits[0].gameObject==button.gameObject;
                    lines.Add((hit?"PASS ":"FAIL ")+button.name+" topmost canvas raycast target");pass&=hit;
                    if(hit && button.name=="暂停") {
                        sim.SetSpeed(3);
                        ExecuteEvents.Execute(button.gameObject,e,ExecuteEvents.pointerDownHandler);
                        ExecuteEvents.Execute(button.gameObject,e,ExecuteEvents.pointerUpHandler);
                        ExecuteEvents.Execute(button.gameObject,e,ExecuteEvents.pointerClickHandler);
                        bool paused=sim.Speed==0;pass&=paused;lines.Add((paused?"PASS ":"FAIL ")+"Pointer event chain pauses world");
                    }
                }
                File.WriteAllLines("../Documentation/Validation/Runtime/pointer-checks.txt",lines);
                SessionState.SetBool(Key,false);EditorApplication.update-=Tick;EditorApplication.Exit(pass?0:1);
            }catch(Exception e){Debug.LogException(e);SessionState.SetBool(Key,false);EditorApplication.update-=Tick;EditorApplication.Exit(1);}
        }
    }
}
