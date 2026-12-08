using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;

namespace TribeObserver
{
    /// <summary>One terrain texture per world; population dots and camera footprint refresh at 5 Hz.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class SandboxMinimap : MaskableGraphic, IPointerClickHandler
    {
        [SerializeField] RawImage terrainImage;
        CivilizationWorld world;
        SandboxCameraController controller;
        Camera viewingCamera;
        Texture2D map;
        float nextRefresh;
        readonly Vector2[] viewport = new Vector2[4];
        public void Bind(CivilizationWorld value, SandboxCameraController cameraController)
        {
            world=value;controller=cameraController;viewingCamera=controller.GetComponent<Camera>();
            if(map) Destroy(map);
            map=new Texture2D(world.Width,world.Height,TextureFormat.RGB24,false) { filterMode=FilterMode.Bilinear };
            var pixels=new Color32[world.Cells.Length];
            for(int i=0;i<pixels.Length;i++) {
                var cell=world.Cells[i];
                pixels[i]=!cell.Walkable ? (cell.Height<6 ? new Color32(69,127,130,255):new Color32(164,154,120,255)) : new Color32(139,161,104,255);
            }
            map.SetPixels32(pixels);map.Apply(false,true);terrainImage.texture=map;SetVerticesDirty();
        }
        void Update() { if(world!=null && Time.unscaledTime>=nextRefresh) { nextRefresh=Time.unscaledTime+.2f;SetVerticesDirty(); } }
        protected override void OnDestroy() { if(map) Destroy(map);base.OnDestroy(); }
        Vector2 Position(float x,float z) => new Vector2(rectTransform.rect.xMin+(x/(world.Width*world.CellSize)+.5f)*rectTransform.rect.width,
            rectTransform.rect.yMin+(z/(world.Height*world.CellSize)+.5f)*rectTransform.rect.height);
        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();if(world==null || !viewingCamera) return;
            foreach(var p in world.Citizens) {
                var pos=Position(p.X,p.Z);Quad(vh,pos-new Vector2(1.6f,1.6f),pos+new Vector2(1.6f,1.6f),new Color32(255,240,194,255));
            }
            var plane=new Plane(Vector3.up,new Vector3(controller.State.FocusX,0,controller.State.FocusZ));
            for(int i=0;i<4;i++) {
                var ray=viewingCamera.ViewportPointToRay(new Vector3(i==1||i==2?1:0,i>=2?1:0,0));
                if(!plane.Raycast(ray,out float d))return;
                var p=ray.GetPoint(d);viewport[i]=Position(p.x,p.z);
                viewport[i]=new Vector2(Mathf.Clamp(viewport[i].x,rectTransform.rect.xMin,rectTransform.rect.xMax),Mathf.Clamp(viewport[i].y,rectTransform.rect.yMin,rectTransform.rect.yMax));
            }
            for(int i=0;i<4;i++)Line(vh,viewport[i],viewport[(i+1)%4],new Color32(255,247,224,255));
        }
        static void Quad(VertexHelper vh,Vector2 lo,Vector2 hi,Color32 c) {
            int i=vh.currentVertCount;vh.AddVert(new Vector3(lo.x,lo.y),c,Vector2.zero);vh.AddVert(new Vector3(lo.x,hi.y),c,Vector2.zero);vh.AddVert(new Vector3(hi.x,hi.y),c,Vector2.zero);vh.AddVert(new Vector3(hi.x,lo.y),c,Vector2.zero);vh.AddTriangle(i,i+1,i+2);vh.AddTriangle(i,i+2,i+3);
        }
        static void Line(VertexHelper vh,Vector2 a,Vector2 b,Color32 c) {
            var n=new Vector2(-(b-a).y,(b-a).x).normalized*.65f;int i=vh.currentVertCount;
            vh.AddVert(a-n,c,Vector2.zero);vh.AddVert(a+n,c,Vector2.zero);vh.AddVert(b+n,c,Vector2.zero);vh.AddVert(b-n,c,Vector2.zero);vh.AddTriangle(i,i+1,i+2);vh.AddTriangle(i,i+2,i+3);
        }
        public void OnPointerClick(PointerEventData e) {
            if(world==null || !RectTransformUtility.ScreenPointToLocalPointInRectangle(rectTransform,e.position,e.pressEventCamera,out var p))return;
            var r=rectTransform.rect;controller.GoTo(new Vector3(((p.x-r.xMin)/r.width-.5f)*world.Width*world.CellSize,0,((p.y-r.yMin)/r.height-.5f)*world.Height*world.CellSize));
        }
    }
}
