using System.Collections.Generic;
using UnityEngine;

namespace TribeObserver
{
    [RequireComponent(typeof(WorldConstructionPresenter))]
    public sealed class WorldPresenter : MonoBehaviour
    {
        [Tooltip("Reviewed production prefabs only; rejected placeholder characters are not used.")]
        [SerializeField] GameObject[] citizenPrefabs = new GameObject[3];
        WorldConstructionPresenter construction;
        CitizenView[] citizens;
        Terrain terrain;
        Transform populationRoot;

        public bool ProductionArtAssigned => citizenPrefabs != null && citizenPrefabs.Length == 3 &&
            citizenPrefabs[0] && citizenPrefabs[1] && citizenPrefabs[2] && construction && construction.ArtAssigned;

        public void Rebuild(CivilizationWorld world, Terrain surface)
        {
            terrain = surface;
            if (populationRoot) { populationRoot.gameObject.SetActive(false); Destroy(populationRoot.gameObject); }
            populationRoot = new GameObject("居民").transform; populationRoot.SetParent(transform);
            construction = GetComponent<WorldConstructionPresenter>();
            if (!construction) construction = gameObject.AddComponent<WorldConstructionPresenter>();
            construction.Bind(world, surface);
            citizens = new CitizenView[world.Citizens.Count];
            foreach (var p in world.Citizens)
            {
                if (citizenPrefabs == null || p.Appearance >= citizenPrefabs.Length || !citizenPrefabs[p.Appearance]) continue;
                var instance = Instantiate(citizenPrefabs[p.Appearance], Ground(p.X, p.Z), Quaternion.identity, populationRoot);
                instance.name = p.Name;
                var view = instance.GetComponent<CitizenView>() ?? instance.AddComponent<CitizenView>();
                view.CitizenId = p.Id; citizens[p.Id] = view;
            }
        }

        public void Render(CivilizationWorld world, float speed)
        {
            if (citizens == null) return;
            foreach (var p in world.Citizens)
                if (p.Id < citizens.Length && citizens[p.Id]) citizens[p.Id].Present(p, Ground(p.X, p.Z), speed);
            construction.Present(world);
        }

        Vector3 Ground(float x, float z)
        {
            var point = new Vector3(x, 0, z);
            if (terrain) point.y = terrain.SampleHeight(point) + terrain.transform.position.y;
            return point;
        }
    }
}
