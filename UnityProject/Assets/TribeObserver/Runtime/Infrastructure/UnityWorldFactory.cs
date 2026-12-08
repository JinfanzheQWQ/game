using System;
using UnityEngine;

namespace TribeObserver
{
    public static class UnityWorldFactory
    {
        public static CivilizationWorld Create(Terrain terrain, int seed, int initialPopulation, float waterHeight)
        {
            if (!terrain) throw new InvalidOperationException("The sandbox requires a Terrain.");
            const int size = 120;
            var cells = new WorldCell[size * size];
            float step = terrain.terrainData.size.x / size;
            for (int z = 0; z < size; z++)
            for (int x = 0; x < size; x++)
            {
                float u = (x + .5f) / size, v = (z + .5f) / size;
                float height = terrain.terrainData.GetInterpolatedHeight(u, v) + terrain.transform.position.y;
                bool walkable = height > waterHeight + .6f && terrain.terrainData.GetSteepness(u, v) < 35f;
                float vegetation = Mathf.PerlinNoise(x * .12f + seed, z * .12f + 37);
                cells[z * size + x] = new WorldCell { Height = height, Walkable = walkable,
                    Food = walkable && vegetation > .42f ? 12 : 0,
                    Tree = walkable && vegetation > .55f ? new TreeData() : null };
            }
            var world = new CivilizationWorld(size, size, step, cells);
            var random = new System.Random(seed);
            // Six loose starting groups. Appearance is independent of geography and future membership.
            for (int group = 0; group < 6; group++)
            {
                int centre = -1;
                for (int attempt = 0; attempt < 2000; attempt++)
                {
                    int candidate = random.Next(cells.Length);
                    if (cells[candidate].Walkable && cells[candidate].Food > 0 && cells[candidate].Wood > 0)
                    { centre = candidate; break; }
                }
                if (centre < 0) throw new InvalidOperationException("No viable starting ground found.");
                int count = initialPopulation / 6 + (group < initialPopulation % 6 ? 1 : 0);
                for (int i = 0; i < count; i++)
                {
                    int candidate = world.CellAt(world.CellX(centre) + random.Next(-12, 13), world.CellZ(centre) + random.Next(-12, 13));
                    if (!cells[candidate].Walkable) candidate = centre;
                    world.AddCitizen(candidate, random.Next(3));
                }
            }
            return world;
        }
    }
}
