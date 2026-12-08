using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.UI;
using TribeObserver;

namespace TribeObserver.EditorTools
{
    [InitializeOnLoad]
    public static class SandboxPlayCheck
    {
        const string Key="TribeObserver.PlayCheck";
        const string SaveKey="tribe-observer-world-v4";
        static double started, pausedAt;
        static int phase, initialTrees;
        static float pausedTime;
        static bool failed;
        static string Out=>Path.GetFullPath("../Documentation/Validation/Runtime");
        static SandboxPlayCheck() { if(SessionState.GetBool(Key,false)) EditorApplication.update+=Tick; }
        public static void Run()
        {
            Directory.CreateDirectory(Out);File.WriteAllText(Out+"/checks.txt", "");SessionState.SetBool(Key,true);
            SandboxConstructionCheck.Reset();
            SessionState.SetBool(Key+".HadSave",PlayerPrefs.HasKey(SaveKey));
            SessionState.SetString(Key+".Save",PlayerPrefs.GetString(SaveKey,""));
            File.WriteAllText(Out+"/resource-rendering.csv", "view,visibleTrees,submittedResourceTriangles,resourceBatches,submissionMilliseconds\n");
            EditorSceneManager.OpenScene("Assets/TribeObserver/Scenes/Wilderness.unity");
            EditorApplication.update-=Tick;EditorApplication.update+=Tick;EditorApplication.EnterPlaymode();
        }
        static void Tick()
        {
            if(!EditorApplication.isPlaying)return;
            try
            {
                var sim=UnityEngine.Object.FindObjectOfType<SandboxSimulation>();
                if(!sim || sim.World==null)return;
                var camera=UnityEngine.Object.FindObjectOfType<SandboxCameraController>();
                var hud=UnityEngine.Object.FindObjectOfType<SandboxHud>();
                if(phase==0)
                {
                    sim.AutomaticSavingEnabled=false;started=EditorApplication.timeSinceStartup;Check(sim.World.Settlements.Count==0,"Initial world has no settlement");
                    foreach(var c in sim.World.Cells)if(c.Tree!=null)initialTrees++;
                    Check(sim.World.ShelterSites.Count==0,"Initial world has zero construction sites");
                    Check(sim.GetComponent<WorldConstructionPresenter>().ArtAssigned,"Reviewed shelter art is assigned");
                    Check(sim.GetComponent<WorldConstructionPresenter>().RenderedSiteCount==0,"Initial scene has no prebuilt rendered shelter");
                    Check(initialTrees>100,"Large world contains independent trees");
                    Check(sim.World.Citizens.Count==36,"Initial population: 36");
                    Capture("01-wilderness",1280,720);
                    var minimap=UnityEngine.Object.FindObjectOfType<SandboxMinimap>();
                    Canvas.ForceUpdateCanvases();
                    var click=new UnityEngine.EventSystems.PointerEventData(UnityEngine.EventSystems.EventSystem.current) {position=RectTransformUtility.WorldToScreenPoint(null,minimap.rectTransform.TransformPoint(minimap.rectTransform.rect.center))};
                    minimap.OnPointerClick(click);Check(Mathf.Abs(camera.State.FocusX)<1 && Mathf.Abs(camera.State.FocusZ)<1,"Minimap center click focuses world center");
                    float beforeDistance=camera.State.Distance;camera.ZoomBy(.2f);Check(camera.State.Distance<beforeDistance,"Zoom moves closer");camera.ZoomBy(-.2f);
                    float beforeX=camera.State.FocusX,beforeZ=camera.State.FocusZ;
                    Invoke("暂停");pausedTime=sim.World.Time;pausedAt=EditorApplication.timeSinceStartup;
                    camera.RotateBy(50);Check(camera.State.FocusX==beforeX && camera.State.FocusZ==beforeZ,"Orbit keeps current focus");phase=1;
                }
                else if(phase==1 && EditorApplication.timeSinceStartup-pausedAt>1.5)
                {
                    Check(Mathf.Abs(sim.World.Time-pausedTime)<.001f,"Pause button freezes simulation");Check(Mathf.Abs(camera.State.Yaw-50)<.01f,"Camera rotates while paused");
                    Capture("02-paused-rotated",1280,720);
                    Invoke("寻找旅人");Check(hud.SelectedCitizen==0,"Resident inspection button selects a real citizen");
                    Invoke("3 倍");Check(sim.Speed==3,"3x button drives application speed");phase=2;
                }
                else if(phase==2 && sim.World.Time>120)
                {
                    int altered=0,stumps=0;foreach(var c in sim.World.Cells)if(c.Tree!=null && c.Tree.Stage!=TreeStage.Standing){altered++;if(c.Tree.Stage==TreeStage.Stump)stumps++;}
                    Check(altered>0,"Autonomous residents fell actual trees");
                    Check(sim.World.Settlements.Count>0,"Groups form through simulation");
                    Check(sim.World.ShelterSites.Count>0,"Residents select persistent building plots");
                    Check(WorldSaveValidator.IsValid(sim.World),"Runtime construction state satisfies save invariants");
                    int cell=-1;for(int i=0;i<sim.World.Cells.Length;i++)if(sim.World.Cells[i].Tree!=null && sim.World.Cells[i].Tree.Stage==TreeStage.Felled){cell=i;break;}
                    if(cell>=0)camera.GoTo(new Vector3(sim.World.CellX(cell),0,sim.World.CellZ(cell)),45);
                    Invoke("暂停");pausedAt=EditorApplication.timeSinceStartup;phase=3;
                    File.WriteAllText(Out+"/simulation.txt",$"Unity Play Mode, actual unscaled Update -> fixed simulation ticks.\nTime={sim.World.Time}\nPeople={sim.World.Citizens.Count}\nSettlements={sim.World.Settlements.Count}\nInitialTrees={initialTrees}\nFelledOrCollected={altered}\nStumps={stumps}\nShelterSites={sim.World.ShelterSites.Count}\n");
                }
                else if(phase==3 && EditorApplication.timeSinceStartup-pausedAt>1)
                {
                    Capture("03-harvest-close",1280,720);Capture("04-mobile-landscape",960,540);
                    string sites=JsonUtility.ToJson(new SiteSnapshot { Sites=sim.World.ShelterSites });
                    float time=sim.World.Time;int treeCount=0;int totalWood=0;float work=0;foreach(var c in sim.World.Cells)if(c.Tree!=null){treeCount++;totalWood+=c.Tree.WoodRemaining;work+=c.Tree.WorkRemaining;}Invoke("保存");sim.World.Tick(.2f);Invoke("读档");
                    int restoredTrees=0;foreach(var c in sim.World.Cells)if(c.Tree!=null)restoredTrees++;Check(treeCount==restoredTrees,"Save/load preserves empty resource cells");
                    int restoredWood=0;float restoredWork=0;foreach(var c in sim.World.Cells)if(c.Tree!=null){restoredWood+=c.Tree.WoodRemaining;restoredWork+=c.Tree.WorkRemaining;}Check(totalWood==restoredWood && Mathf.Abs(work-restoredWork)<.001f,"Save/load preserves harvested timber and felling work");
                    Check(Mathf.Abs(sim.World.Time-time)<.001f,"Save/load restores actual runtime world");
                    Check(sites==JsonUtility.ToJson(new SiteSnapshot { Sites=sim.World.ShelterSites }),"Unity save/load preserves plots, delivered timber and construction labour");
                    SandboxConstructionCheck.Verify(sim);
                    camera.GoTo(new Vector3(camera.State.FocusX,0,camera.State.FocusZ),95);pausedAt=EditorApplication.timeSinceStartup;phase=31;
                }
                else if(phase==31 && EditorApplication.timeSinceStartup-pausedAt>1)
                {
                    Capture("06-middle-distance",1280,720);
                    camera.GoTo(Vector3.zero,340);pausedAt=EditorApplication.timeSinceStartup;phase=4;
                }
                else if(phase==4 && EditorApplication.timeSinceStartup-pausedAt>1)
                {
                    Capture("05-overview",1280,720);Canvas.ForceUpdateCanvases();
                    foreach(var button in UnityEngine.Object.FindObjectsOfType<UnityEngine.UI.Button>())Check(((RectTransform)button.transform).rect.height>=48,"Button target >=48: "+button.name);
                    File.AppendAllText(Out+"/checks.txt",failed?"FAIL\n":"PASS\n");
                    RestoreSave();SessionState.SetBool(Key,false);EditorApplication.update-=Tick;EditorApplication.Exit(failed?1:0);
                }
                if(phase==2)SandboxConstructionCheck.Observe(sim);
                if(EditorApplication.timeSinceStartup-started>150 && phase>0)throw new TimeoutException("Play check timed out");
            }
            catch(Exception e){Debug.LogException(e);File.AppendAllText(Out+"/checks.txt",e+"\n");RestoreSave();SessionState.SetBool(Key,false);EditorApplication.update-=Tick;EditorApplication.Exit(1);}
        }
        [Serializable] sealed class SiteSnapshot { public System.Collections.Generic.List<ShelterData> Sites; }
        static void RestoreSave()
        {
            if(SessionState.GetBool(Key+".HadSave",false))PlayerPrefs.SetString(SaveKey,SessionState.GetString(Key+".Save",""));
            else PlayerPrefs.DeleteKey(SaveKey);
            PlayerPrefs.Save();SessionState.EraseString(Key+".Save");
        }
        static void Invoke(string name)
        {
            foreach(var b in UnityEngine.Object.FindObjectsOfType<UnityEngine.UI.Button>())if(b.name==name){b.onClick.Invoke();return;}
            throw new InvalidOperationException("Missing UI action "+name);
        }
        public static void Check(bool condition,string label){File.AppendAllText(Out+"/checks.txt",(condition?"PASS ":"FAIL ")+label+"\n");if(!condition)failed=true;}
        public static void Capture(string name,int width,int height,bool requireResources=true)
        {
            var camera=Camera.main;var canvas=UnityEngine.Object.FindObjectOfType<Canvas>();
            var oldMode=canvas.renderMode;var oldCamera=canvas.worldCamera;var oldDistance=canvas.planeDistance;var oldTarget=camera.targetTexture;var oldActive=RenderTexture.active;float oldAspect=camera.aspect;
            var rt=new RenderTexture(width,height,24);var texture=new Texture2D(width,height,TextureFormat.RGB24,false);
            try
            {
                camera.targetTexture=rt;camera.aspect=(float)width/height;canvas.renderMode=RenderMode.ScreenSpaceCamera;canvas.worldCamera=camera;canvas.planeDistance=1;
                Canvas.ForceUpdateCanvases();
                var resources=UnityEngine.Object.FindObjectOfType<WorldResourcePresenter>();
                var watch=System.Diagnostics.Stopwatch.StartNew();resources.RenderVisibleResources();watch.Stop();
                File.AppendAllText(Out+"/resource-rendering.csv",FormattableString.Invariant($"{name},{resources.VisibleTreeCount},{resources.SubmittedTriangles},{resources.SubmittedBatches},{watch.Elapsed.TotalMilliseconds:F3}\n"));
                if(requireResources)Check(resources.VisibleTreeCount>0,"Visible resource instances: "+name);
                Check(resources.SubmittedTriangles>=0 && resources.SubmittedTriangles<600000,"Resource triangle ceiling: "+name);
                UnityEngine.Object.FindObjectOfType<CitizenObservationOverlay>()?.RenderMarkers();camera.Render();RenderTexture.active=rt;texture.ReadPixels(new Rect(0,0,width,height),0,0);texture.Apply();File.WriteAllBytes(Out+"/"+name+".png",texture.EncodeToPNG());
            }
            finally {canvas.renderMode=oldMode;canvas.worldCamera=oldCamera;canvas.planeDistance=oldDistance;camera.targetTexture=oldTarget;camera.aspect=oldAspect;RenderTexture.active=oldActive;UnityEngine.Object.DestroyImmediate(texture);rt.Release();UnityEngine.Object.DestroyImmediate(rt);}
        }
    }
}
