using System;
using System.IO;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;
using TribeObserver;

namespace TribeObserver.EditorTools
{
    /// <summary>Repeatable scene authoring, isolated from simulation and runtime UI.</summary>
    public static class SandboxSceneBuilder
    {
        const string Root="Assets/TribeObserver";
        const string Generated=Root+"/Generated";
        static readonly Color Paper=new Color(.97f,.95f,.88f,.98f), Ink=new Color(.10f,.17f,.12f), Accent=new Color(.28f,.38f,.25f);
        static TMP_FontAsset font;
        public static void Build()
        {
            Directory.CreateDirectory(Generated);Directory.CreateDirectory(Root+"/Scenes");
            var scene=EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
            SetupPipeline();
            var terrain=CreateTerrain();
            var sun=new GameObject("Sunlight").AddComponent<Light>();sun.type=LightType.Directional;sun.intensity=1.15f;sun.color=new Color(1,.94f,.79f);sun.shadows=LightShadows.Soft;sun.transform.rotation=Quaternion.Euler(48,-35,0);
            RenderSettings.ambientMode=AmbientMode.Flat;RenderSettings.ambientLight=new Color(.67f,.72f,.66f);RenderSettings.fog=false;
            var cam=new GameObject("OverheadCamera").AddComponent<Camera>();cam.tag="MainCamera";cam.clearFlags=CameraClearFlags.SolidColor;cam.backgroundColor=new Color(.73f,.77f,.65f);cam.fieldOfView=43;cam.nearClipPlane=.3f;cam.farClipPlane=1200;cam.allowHDR=false;
            var orbit=cam.gameObject.AddComponent<SandboxCameraController>();orbit.State.Distance=245;orbit.State.MinX=orbit.State.MinZ=-240;orbit.State.MaxX=orbit.State.MaxZ=240;orbit.State.MaxDistance=440;
            cam.transform.rotation=Quaternion.Euler(72,0,0);cam.transform.position=new Vector3(0,12,0)-cam.transform.forward*245;
            var sim=new GameObject("CivilizationSimulation").AddComponent<SandboxSimulation>();
            var resources=sim.GetComponent<WorldResourcePresenter>();
            var material=Material("Woodland","Universal Render Pipeline/Lit",Color.white);material.mainTexture=AssetDatabase.LoadAssetAtPath<Texture2D>(Root+"/Art/Woodland/T_WoodlandPalette.png");material.SetFloat("_Smoothness",0);material.enableInstancing=true;
            Set(resources,"standingTree",Mesh("Oak"));Set(resources,"standingTreeFar",Mesh("OakFar"));Set(resources,"fallenWood",Mesh("Timber"));Set(resources,"stump",Mesh("Stump"));Set(resources,"resourceMaterial",material);Set(resources,"observingCamera",cam);
            if (File.Exists(Root+"/Art/Oak003/Oak.fbx")) SandboxOakArt.Configure(resources);
            if (File.Exists(Root+"/Art/Shelter001/Shelter3.fbx")) SandboxShelterArt.Configure(sim.GetComponent<WorldConstructionPresenter>());
            CreateObservationMarkers(sim,cam);
            CreateUI(sim,orbit);
            PlayerSettings.companyName="TribeObserver";PlayerSettings.productName="荒野纪事 · 沙盘开发版";PlayerSettings.defaultScreenWidth=1280;PlayerSettings.defaultScreenHeight=720;PlayerSettings.fullScreenMode=FullScreenMode.Windowed;PlayerSettings.runInBackground=true;
            EditorSceneManager.SaveScene(scene,Root+"/Scenes/Wilderness.unity");
            EditorBuildSettings.scenes=new[]{new EditorBuildSettingsScene(Root+"/Scenes/Wilderness.unity",true)};
            AssetDatabase.SaveAssets();Debug.Log("[SandboxBuild] Scene saved; terrain, resource meshes, camera and Chinese HUD connected.");
        }
        static void CreateObservationMarkers(SandboxSimulation sim,Camera camera)
        {
            var mesh=new Mesh {name="ResidentObservationRing"};
            const int segments=24;var vertices=new Vector3[segments*2];var triangles=new int[segments*6];
            for(int i=0;i<segments;i++) {
                float a=i*Mathf.PI*2/segments;vertices[i*2]=new Vector3(Mathf.Cos(a)*.7f,0,Mathf.Sin(a)*.7f);vertices[i*2+1]=vertices[i*2]*.60f;
                int n=(i+1)%segments*2,t=i*6;triangles[t]=i*2;triangles[t+1]=n+1;triangles[t+2]=n;triangles[t+3]=i*2;triangles[t+4]=i*2+1;triangles[t+5]=n+1;
            }
            mesh.vertices=vertices;mesh.triangles=triangles;mesh.RecalculateNormals();mesh.RecalculateBounds();mesh=Save(mesh,Generated+"/ResidentRing.asset");
            var material=Material("ObservationGold","Universal Render Pipeline/Unlit",new Color(1,.85f,.42f));material.enableInstancing=true;
            var overlay=sim.gameObject.AddComponent<CitizenObservationOverlay>();Set(overlay,"simulation",sim);Set(overlay,"observingCamera",camera);Set(overlay,"markerMaterial",material);Set(overlay,"markerMesh",mesh);
        }
        static Mesh Mesh(string name)
        {
            var root=AssetDatabase.LoadAssetAtPath<GameObject>(Root+"/Art/Woodland/"+name+".fbx");
            if(!root)throw new InvalidOperationException("Missing reviewed woodland model: "+name);
            return root.GetComponentInChildren<MeshFilter>().sharedMesh;
        }
        static void SetupPipeline()
        {
            var renderer=ScriptableObject.CreateInstance<UniversalRendererData>();renderer=Save(renderer,Generated+"/SandboxRenderer.asset");
            var pipeline=UniversalRenderPipelineAsset.Create(renderer);pipeline.msaaSampleCount=2;pipeline.shadowDistance=180;pipeline.renderScale=1;
            pipeline=Save(pipeline,Generated+"/SandboxPipeline.asset");GraphicsSettings.defaultRenderPipeline=pipeline;QualitySettings.renderPipeline=pipeline;
        }
        public static float Height(float x,float z)
        {
            float river=x-(Mathf.Sin(z*.015f)*46+z*.20f);
            float d=Mathf.Abs(river);
            float hills=Mathf.Pow(Mathf.PerlinNoise(x*.006f+19,z*.006f+7),3)*30;
            float land=10+hills+Mathf.PerlinNoise(x*.026f+10,z*.026f+10)*3;
            return Mathf.Lerp(2.3f,land,Mathf.SmoothStep(0,1,Mathf.InverseLerp(6,23,d)));
        }
        static Terrain CreateTerrain()
        {
            var data=new TerrainData {heightmapResolution=513,size=new Vector3(600,60,600),alphamapResolution=128,baseMapResolution=512};
            var heights=new float[513,513];
            for(int z=0;z<513;z++)for(int x=0;x<513;x++)heights[z,x]=Height(x/512f*600-300,z/512f*600-300)/60;
            data.SetHeights(0,0,heights);
            var tex=new Texture2D(512,512,TextureFormat.RGB24,true);var pixels=new Color[512*512];
            var grassA=new Color(.43f,.56f,.36f);var grassB=new Color(.57f,.66f,.43f);var sand=new Color(.76f,.70f,.48f);var rock=new Color(.63f,.61f,.47f);
            for(int z=0;z<512;z++)for(int x=0;x<512;x++) {
                float wx=x/511f*600-300,wz=z/511f*600-300,h=Height(wx,wz),n=Mathf.PerlinNoise(wx*.022f+51,wz*.022f+20);
                var color=Color.Lerp(grassA,grassB,n);color=Color.Lerp(sand,color,Mathf.InverseLerp(5.5f,11,h));color=Color.Lerp(color,rock,Mathf.InverseLerp(22,33,h));
                pixels[z*512+x]=color*(.975f+.05f*Mathf.PerlinNoise(x*.38f,z*.38f));
            }
            tex.SetPixels(pixels);tex.Apply();File.WriteAllBytes(Generated+"/TerrainColor.png",tex.EncodeToPNG());UnityEngine.Object.DestroyImmediate(tex);AssetDatabase.ImportAsset(Generated+"/TerrainColor.png");
            var layer=new TerrainLayer {diffuseTexture=AssetDatabase.LoadAssetAtPath<Texture2D>(Generated+"/TerrainColor.png"),tileSize=new Vector2(600,600)};layer=Save(layer,Generated+"/Grass.terrainlayer");data.terrainLayers=new[]{layer};
            data=Save(data,Generated+"/WildernessTerrain.asset");var go=Terrain.CreateTerrainGameObject(data);go.name="ContinuousWilderness";go.transform.position=new Vector3(-300,0,-300);go.layer=8;
            var terrain=go.GetComponent<Terrain>();terrain.materialTemplate=Material("Terrain","Universal Render Pipeline/Terrain/Lit",Color.white);terrain.heightmapPixelError=8;
            var water=GameObject.CreatePrimitive(PrimitiveType.Plane);water.name="RiverSurface";water.transform.position=new Vector3(0,5,0);water.transform.localScale=new Vector3(60,1,60);UnityEngine.Object.DestroyImmediate(water.GetComponent<Collider>());
            water.GetComponent<Renderer>().sharedMaterial=Material("River","Universal Render Pipeline/Lit",new Color(.26f,.53f,.51f));
            return terrain;
        }
        static Material Material(string name,string shader,Color color)
        {
            var material=new Material(Shader.Find(shader));material.name=name;material.color=color;material.SetFloat("_Smoothness",.08f);material=Save(material,Generated+"/"+name+".mat");return material;
        }
        static T Save<T>(T asset,string path) where T : UnityEngine.Object
        {
            var existing=AssetDatabase.LoadMainAssetAtPath(path);
            if(existing) { EditorUtility.CopySerialized(asset,existing);UnityEngine.Object.DestroyImmediate(asset); }
            else AssetDatabase.CreateAsset(asset,path);
            return existing ? (T)existing : asset;
        }
        static void Set(UnityEngine.Object target,string name,UnityEngine.Object value) { var s=new SerializedObject(target);s.FindProperty(name).objectReferenceValue=value;s.ApplyModifiedPropertiesWithoutUndo(); }
        static void CreateUI(SandboxSimulation simulation,SandboxCameraController orbit)
        {
            // TMP's essential shader resources are imported only when absent.
            if(!Directory.Exists("Assets/TextMesh Pro/Resources"))AssetDatabase.ImportPackage(UnityEditor.PackageManager.PackageInfo.FindForAssetPath("Packages/com.unity.textmeshpro").resolvedPath+"/Package Resources/TMP Essential Resources.unitypackage",false);
            font=AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(Generated+"/NotoChinese.asset");
            if(!font) {
                font=TMP_FontAsset.CreateFontAsset(AssetDatabase.LoadAssetAtPath<Font>(Root+"/Fonts/NotoSansCJKsc-Regular.otf"),32,5,UnityEngine.TextCore.LowLevel.GlyphRenderMode.SDFAA,2048,2048);
                font.name="NotoChinese";font.atlasPopulationMode=AtlasPopulationMode.Dynamic;AssetDatabase.CreateAsset(font,Generated+"/NotoChinese.asset");AssetDatabase.AddObjectToAsset(font.material,font);
                foreach(var atlas in font.atlasTextures)AssetDatabase.AddObjectToAsset(atlas,font);
            }
            var canvas=new GameObject("ObservationHUD",typeof(Canvas),typeof(CanvasScaler),typeof(GraphicRaycaster));canvas.GetComponent<Canvas>().renderMode=RenderMode.ScreenSpaceOverlay;
            var scaler=canvas.GetComponent<CanvasScaler>();scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize;scaler.referenceResolution=new Vector2(1280,720);scaler.screenMatchMode=CanvasScaler.ScreenMatchMode.Expand;
            var safe=Rect("SafeArea",canvas.transform,Vector2.zero,Vector2.one,Vector2.zero,Vector2.zero);safe.gameObject.AddComponent<SafeAreaPanel>();
            var hud=canvas.AddComponent<SandboxHud>();Set(hud,"simulation",simulation);Set(hud,"cameraController",orbit);
            var top=Panel("WorldSummary",safe,new Vector2(0,1),new Vector2(20,-20),new Vector2(294,132));
            Label("Title",top,"荒 野 纪 事",26,new Vector2(18,-12),new Vector2(258,36));
            Set(hud,"summary",Label("Summary",top,"",19,new Vector2(18,-58),new Vector2(258,62)));
            var clock=Panel("WorldClock",safe,new Vector2(.5f,1),new Vector2(-195,-20),new Vector2(390,48));Set(hud,"clock",Label("Clock",clock,"",18,new Vector2(16,-8),new Vector2(360,32)));
            var info=Panel("Observation",safe,new Vector2(1,1),new Vector2(-298,-20),new Vector2(278,172));Set(hud,"detail",Label("Detail",info,"",23,new Vector2(18,-12),new Vector2(242,148)));
            var hist=Panel("History",safe,new Vector2(0,0),new Vector2(20,202),new Vector2(310,102));Set(hud,"history",Label("HistoryText",hist,"",18,new Vector2(16,-10),new Vector2(278,82)));
            var controls=Panel("TimeControls",safe,new Vector2(.5f,0),new Vector2(-306,78),new Vector2(612,62));
            Button(controls,"暂停",8,58,hud.Pause);Button(controls,"1 倍",72,58,hud.NormalSpeed);Button(controls,"3 倍",136,58,hud.FastSpeed);Button(controls,"寻找旅人",210,112,hud.NextCitizen);Button(controls,"全景",328,76,hud.Overview);Button(controls,"保存",410,88,hud.Save);Button(controls,"读档",504,98,hud.Load);
            var hint=Panel("Help",safe,new Vector2(.5f,0),new Vector2(-240,115),new Vector2(480,30));Set(hud,"feedback",Label("Feedback",hint,"",16,new Vector2(12,-2),new Vector2(456,26)));
            var mapPanel=Panel("MapFrame",safe,new Vector2(1,0),new Vector2(-202,226),new Vector2(182,210));Label("MapTitle",mapPanel,"世界 · 点击定位",17,new Vector2(12,-8),new Vector2(158,26));
            var image=Rect("TerrainMap",mapPanel,new Vector2(0,1),new Vector2(0,1),new Vector2(12,-42),new Vector2(158,156)).gameObject.AddComponent<RawImage>();image.raycastTarget=false;
            var overlay=Rect("PopulationAndView",image.transform,Vector2.zero,Vector2.one,Vector2.zero,Vector2.zero).gameObject.AddComponent<SandboxMinimap>();Set(overlay,"terrainImage",image);Set(hud,"minimap",overlay);
            new GameObject("UIEvents",typeof(EventSystem),typeof(StandaloneInputModule));
        }
        static RectTransform Rect(string name,Transform parent,Vector2 min,Vector2 max,Vector2 pos,Vector2 size)
        {
            var r=new GameObject(name,typeof(RectTransform)).GetComponent<RectTransform>();r.SetParent(parent,false);r.anchorMin=min;r.anchorMax=max;r.pivot=new Vector2(0,1);r.anchoredPosition=pos;r.sizeDelta=size;return r;
        }
        static RectTransform Panel(string name,Transform parent,Vector2 anchor,Vector2 pos,Vector2 size)
        {
            var r=Rect(name,parent,anchor,anchor,pos,size);var img=r.gameObject.AddComponent<UnityEngine.UI.Image>();img.color=Paper;
            var shadow=r.gameObject.AddComponent<Shadow>();shadow.effectColor=new Color(.15f,.20f,.15f,.16f);shadow.effectDistance=new Vector2(0,-3);return r;
        }
        static TMP_Text Label(string name,Transform parent,string text,int size,Vector2 pos,Vector2 bounds)
        {
            var r=Rect(name,parent,new Vector2(0,1),new Vector2(0,1),pos,bounds);var label=r.gameObject.AddComponent<TextMeshProUGUI>();label.font=font;label.fontSize=size;label.color=Ink;label.text=text;label.raycastTarget=false;label.enableWordWrapping=true;return label;
        }
        static void Button(Transform parent,string text,int x,int width,UnityEngine.Events.UnityAction callback)
        {
            var r=Rect(text,parent,new Vector2(0,1),new Vector2(0,1),new Vector2(x,-7),new Vector2(width,48));var image=r.gameObject.AddComponent<UnityEngine.UI.Image>();image.color=Accent;
            var button=r.gameObject.AddComponent<UnityEngine.UI.Button>();button.targetGraphic=image;var colors=button.colors;colors.highlightedColor=new Color(1.13f,1.13f,1.13f);colors.pressedColor=new Color(.72f,.78f,.70f);colors.fadeDuration=.12f;button.colors=colors;
            var label=Label("Label",r,text,18,new Vector2(0,0),new Vector2(width,48));label.alignment=TextAlignmentOptions.Center;label.color=Paper;UnityEventTools.AddPersistentListener(button.onClick,callback);
        }
    }
}
