using System.Collections.Generic;
using UnityEngine;

namespace TribeObserver
{
    /// <summary>Projects persistent construction records. Meshes change only when their visual stage changes.</summary>
    public sealed class WorldConstructionPresenter : MonoBehaviour
    {
        [SerializeField] Mesh[] stageMeshes = new Mesh[4];
        [SerializeField] Mesh[] distantStageMeshes = new Mesh[4];
        [SerializeField] Material shelterMaterial;
        [SerializeField] Mesh deliveredTimberMesh;
        sealed class SiteView
        {
            public MeshFilter Near, Far;
            public GameObject FirstTimber, SecondTimber;
            public int Stage = -1;
        }
        readonly List<SiteView> views = new List<SiteView>();
        Transform root;
        Terrain terrain;
        int revision = -1;
        public int RenderedSiteCount => views.Count;
        public bool ArtAssigned => shelterMaterial && deliveredTimberMesh && Ready(stageMeshes) && Ready(distantStageMeshes);
        static bool Ready(Mesh[] meshes)
        {
            if (meshes == null || meshes.Length != 4) return false;
            for (int i = 0; i < meshes.Length; i++) if (!meshes[i]) return false;
            return true;
        }
        public void Bind(CivilizationWorld world, Terrain surface)
        {
            terrain = surface; revision = -1; views.Clear();
            if (root) { root.gameObject.SetActive(false); Destroy(root.gameObject); }
            root = new GameObject("真实工地与住所").transform; root.SetParent(transform, false);
            Present(world);
        }
        public int PresentedStage(int id) => id >= 0 && id < views.Count ? views[id].Stage : -1;
        public void Present(CivilizationWorld world)
        {
            if (!ArtAssigned || !root || revision == world.StructureRevision) return;
            revision = world.StructureRevision;
            foreach (var site in world.ShelterSites)
            {
                if (site.Id == views.Count) views.Add(Create(world, site));
                var view = views[site.Id];
                view.FirstTimber.SetActive(site.Stage == 0 && site.DeliveredTimber > 0);
                view.SecondTimber.SetActive(site.Stage == 0 && site.DeliveredTimber > 4);
                if (view.Stage == site.Stage) continue;
                view.Near.sharedMesh = stageMeshes[site.Stage];
                view.Far.sharedMesh = distantStageMeshes[site.Stage];
                view.Stage = site.Stage;
            }
        }
        SiteView Create(CivilizationWorld world, ShelterData site)
        {
            var holder = new GameObject("住所地块 " + site.Id); holder.transform.SetParent(root, false);
            float x = world.CellX(site.Cell), z = world.CellZ(site.Cell);
            float ground = terrain ? terrain.SampleHeight(new Vector3(x,0,z)) + terrain.transform.position.y : world.Cells[site.Cell].Height;
            holder.transform.position = new Vector3(x, ground - .08f, z);
            // SandboxShelterArt verifies FBX axis witnesses and bakes each mesh to +Z front.
            var forward = new Vector3(world.CellX(site.WorkCell)-x, 0, world.CellZ(site.WorkCell)-z);
            holder.transform.rotation = Quaternion.LookRotation(forward);
            var near = Child(holder.transform, "近景", out var nearRenderer);
            var far = Child(holder.transform, "远景", out var farRenderer);
            var lod = holder.AddComponent<LODGroup>();
            lod.SetLODs(new[] { new LOD(.08f, new Renderer[] { nearRenderer }), new LOD(.006f, new Renderer[] { farRenderer }) });
            lod.localReferencePoint = new Vector3(0,1.5f,0); lod.size = 5.5f;
            var first = Timber(holder.transform, -.55f);
            var second = Timber(holder.transform, .55f);
            return new SiteView { Near = near, Far = far, FirstTimber = first, SecondTimber = second };
        }
        GameObject Timber(Transform parent, float x)
        {
            var filter = Child(parent, "送达的木料", out var renderer);
            filter.sharedMesh = deliveredTimberMesh;
            filter.transform.localPosition = new Vector3(x, .08f, 0);
            filter.gameObject.SetActive(false);
            return filter.gameObject;
        }
        MeshFilter Child(Transform parent, string name, out MeshRenderer renderer)
        {
            var child = new GameObject(name); child.transform.SetParent(parent, false);
            var filter = child.AddComponent<MeshFilter>(); renderer = child.AddComponent<MeshRenderer>();
            renderer.sharedMaterial = shelterMaterial;
            return filter;
        }
    }
}
