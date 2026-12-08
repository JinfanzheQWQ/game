using UnityEngine;
using UnityEngine.Rendering;

namespace TribeObserver
{
    /// <summary>Optional observation symbols for locating residents, independent of character model availability.</summary>
    public sealed class CitizenObservationOverlay : MonoBehaviour
    {
        [SerializeField] SandboxSimulation simulation;
        [SerializeField] Camera observingCamera;
        [SerializeField] Material markerMaterial;
        [SerializeField] Mesh markerMesh;
        readonly Matrix4x4[] instances = new Matrix4x4[1023];
        Terrain terrain;
        void Awake() { terrain=Terrain.activeTerrain; }
        void LateUpdate() => RenderMarkers();
        public void RenderMarkers()
        {
            var world=simulation ? simulation.World : null;
            if(world==null || !markerMaterial || !markerMesh || !observingCamera || !SystemInfo.supportsInstancing)return;
            int count=0;
            foreach(var person in world.Citizens)
            {
                var pos=new Vector3(person.X,world.Cells[person.Cell].Height+.08f,person.Z);
                if(terrain)pos.y=terrain.SampleHeight(pos)+terrain.transform.position.y+.08f;
                instances[count++]=Matrix4x4.TRS(pos,Quaternion.identity,Vector3.one);
                if(count==instances.Length){Draw(count);count=0;}
            }
            if(count>0)Draw(count);
        }
        void Draw(int count) => Graphics.DrawMeshInstanced(markerMesh,0,markerMaterial,instances,count,null,
            ShadowCastingMode.Off,false,gameObject.layer,observingCamera,LightProbeUsage.Off);
    }
}
