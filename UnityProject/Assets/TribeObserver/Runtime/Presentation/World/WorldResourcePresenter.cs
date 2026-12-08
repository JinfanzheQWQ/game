using System.Collections.Generic;
using UnityEngine;
using UnityEngine.Rendering;

namespace TribeObserver
{
    /// <summary>Draws actual simulation resources. Visibility never controls harvesting or persistence.</summary>
    public sealed class WorldResourcePresenter : MonoBehaviour
    {
        const int ChunkSide = 16;
        const int ChunkCapacity = ChunkSide * ChunkSide;
        [SerializeField] Mesh standingTree, standingTreeMiddle, standingTreeFar, fallenWood, stump;
        [SerializeField] Material resourceMaterial, treeMaterial;
        [SerializeField, Range(.01f, .3f)] float nearScreenHeight = .10f;
        [SerializeField, Range(.005f, .1f)] float middleScreenHeight = .035f;
        [SerializeField] Camera observingCamera;
        [SerializeField, Min(.1f)] float modelScale = 1f;
        readonly Plane[] frustum = new Plane[6];
        readonly HashSet<int> dirtyChunks = new HashSet<int>();
        CivilizationWorld world;
        Terrain terrain;
        Chunk[] chunks;
        int columns;
        readonly Matrix4x4[] nearTrees = new Matrix4x4[ChunkCapacity];
        readonly Matrix4x4[] middleTrees = new Matrix4x4[ChunkCapacity];
        readonly Matrix4x4[] farTrees = new Matrix4x4[ChunkCapacity];
        public int VisibleTreeCount { get; private set; }
        public int SubmittedTriangles { get; private set; }
        public int SubmittedBatches { get; private set; }
        int nearTriangles, middleTriangles, farTriangles, logTriangles, stumpTriangles;
        Bounds treeBounds;

        sealed class Chunk
        {
            public readonly Matrix4x4[] Trees = new Matrix4x4[ChunkCapacity];
            public readonly Matrix4x4[] Logs = new Matrix4x4[ChunkCapacity];
            public readonly Matrix4x4[] Stumps = new Matrix4x4[ChunkCapacity];
            public int TreeCount, LogCount, StumpCount;
            public Bounds Bounds;
        }

        public bool ProductionArtAssigned => standingTree && fallenWood && stump && resourceMaterial;

        public void Bind(CivilizationWorld simulation, Terrain surface)
        {
            if (world != null) world.TreeChanged -= MarkDirty;
            world = simulation; terrain = surface;
            if (!observingCamera) observingCamera = Camera.main;
            columns = (world.Width + ChunkSide - 1) / ChunkSide;
            int rows = (world.Height + ChunkSide - 1) / ChunkSide;
            chunks = new Chunk[columns * rows];
            dirtyChunks.Clear();
            for (int i = 0; i < chunks.Length; i++) { chunks[i] = new Chunk(); dirtyChunks.Add(i); }
            // Multiple fixed simulation ticks between frames accumulate here; none are lost.
            world.TreeChanged += MarkDirty;
            if (resourceMaterial) resourceMaterial.enableInstancing = true;
            if (treeMaterial) treeMaterial.enableInstancing = true;
            nearTriangles = Triangles(standingTree);
            middleTriangles = Triangles(standingTreeMiddle ? standingTreeMiddle : standingTreeFar ? standingTreeFar : standingTree);
            farTriangles = Triangles(standingTreeFar ? standingTreeFar : standingTree);
            logTriangles = Triangles(fallenWood); stumpTriangles = Triangles(stump);
            if (standingTree)
            {
                treeBounds = standingTree.bounds;
                if (standingTreeMiddle) treeBounds.Encapsulate(standingTreeMiddle.bounds);
                if (standingTreeFar) treeBounds.Encapsulate(standingTreeFar.bounds);
            }
        }

        void OnDestroy() { if (world != null) world.TreeChanged -= MarkDirty; }

        void MarkDirty(int cell) => dirtyChunks.Add((cell / world.Width / ChunkSide) * columns + cell % world.Width / ChunkSide);

        void LateUpdate() => RenderVisibleResources();

        public void RenderVisibleResources()
        {
            VisibleTreeCount = SubmittedTriangles = SubmittedBatches = 0;
            if (world == null || !ProductionArtAssigned || !observingCamera || !SystemInfo.supportsInstancing) return;
            foreach (int index in dirtyChunks) RebuildChunk(index);
            dirtyChunks.Clear();
            GeometryUtility.CalculateFrustumPlanes(observingCamera, frustum);
            var cameraPosition = observingCamera.transform.position;
            var cameraForward = observingCamera.transform.forward;
            float projection = observingCamera.orthographic ? 1f / (2f * observingCamera.orthographicSize)
                : 1f / (2f * Mathf.Tan(observingCamera.fieldOfView * .5f * Mathf.Deg2Rad));
            var foliage = treeMaterial ? treeMaterial : resourceMaterial;
            foreach (var chunk in chunks)
            {
                if (!GeometryUtility.TestPlanesAABB(frustum, chunk.Bounds)) continue;
                int nearCount = 0, middleCount = 0, farCount = 0;
                for (int i = 0; i < chunk.TreeCount; i++)
                {
                    var matrix = chunk.Trees[i];
                    var bounds = TransformBounds(treeBounds, matrix);
                    if (!GeometryUtility.TestPlanesAABB(frustum, bounds)) continue;
                    float depth = Vector3.Dot(bounds.center - cameraPosition, cameraForward);
                    float height = bounds.size.y * projection / (observingCamera.orthographic ? 1f : Mathf.Max(.1f, depth));
                    if (height >= nearScreenHeight) nearTrees[nearCount++] = matrix;
                    else if (height >= middleScreenHeight) middleTrees[middleCount++] = matrix;
                    else farTrees[farCount++] = matrix;
                }
                VisibleTreeCount += nearCount + middleCount + farCount;
                Draw(standingTree, foliage, nearTrees, nearCount, nearTriangles);
                Draw(standingTreeMiddle ? standingTreeMiddle : standingTreeFar ? standingTreeFar : standingTree,
                    foliage, middleTrees, middleCount, middleTriangles);
                Draw(standingTreeFar ? standingTreeFar : standingTree, foliage, farTrees, farCount, farTriangles);
                Draw(fallenWood, resourceMaterial, chunk.Logs, chunk.LogCount, logTriangles);
                Draw(stump, resourceMaterial, chunk.Stumps, chunk.StumpCount, stumpTriangles);
            }
        }

        static int Triangles(Mesh mesh) => mesh ? (int)mesh.GetIndexCount(0) / 3 : 0;

        void Draw(Mesh mesh, Material material, Matrix4x4[] matrices, int count, int triangles)
        {
            if (count == 0) return;
            Graphics.DrawMeshInstanced(mesh, 0, material, matrices, count, null,
                ShadowCastingMode.On, true, gameObject.layer, observingCamera, LightProbeUsage.Off);
            SubmittedTriangles += count * triangles; SubmittedBatches++;
        }

        void RebuildChunk(int index)
        {
            var chunk = chunks[index];
            chunk.TreeCount = chunk.LogCount = chunk.StumpCount = 0;
            int startX = index % columns * ChunkSide, startZ = index / columns * ChunkSide;
            bool hasBounds = false;
            for (int z = startZ; z < Mathf.Min(startZ + ChunkSide, world.Height); z++)
            for (int x = startX; x < Mathf.Min(startX + ChunkSide, world.Width); x++)
            {
                int cell = z * world.Width + x;
                var tree = world.Cells[cell].Tree;
                if (tree == null) continue;
                // The resident stands at the cell center, alongside the resource rather than inside its trunk.
                var position = new Vector3(world.CellX(cell) + world.CellSize * (.13f + (cell * 73 % 101) / 101f * .25f), world.Cells[cell].Height,
                    world.CellZ(cell) + world.CellSize * (-.38f + (cell * 151 % 103) / 103f * .76f));
                if (terrain) position.y = terrain.SampleHeight(position) + terrain.transform.position.y;
                var rotation = Quaternion.Euler(0, cell * 137.508f % 360, 0);
                float variation = .85f + (cell * 37 % 97) / 97f * .35f;
                var matrix = Matrix4x4.TRS(position, rotation, Vector3.one * modelScale * variation);
                if (tree.Stage == TreeStage.Standing)
                { chunk.Trees[chunk.TreeCount++] = matrix; Encapsulate(chunk, treeBounds, matrix, ref hasBounds); }
                else
                {
                    chunk.Stumps[chunk.StumpCount++] = matrix;
                    Encapsulate(chunk, stump.bounds, matrix, ref hasBounds);
                    if (tree.Stage == TreeStage.Felled)
                    {
                        // Remaining pile volume follows the actual uncollected timber.
                        float scale = Mathf.Pow(tree.WoodRemaining / 20f, 1f / 3f) * modelScale;
                        var pile = Matrix4x4.TRS(position + rotation * Vector3.forward * 1.2f, rotation, Vector3.one * scale);
                        chunk.Logs[chunk.LogCount++] = pile;
                        Encapsulate(chunk, fallenWood.bounds, pile, ref hasBounds);
                    }
                }
            }
        }

        static void Encapsulate(Chunk chunk, Bounds local, Matrix4x4 matrix, ref bool initialized)
        {
            var bounds = TransformBounds(local, matrix);
            if (!initialized) { chunk.Bounds = bounds; initialized = true; }
            else chunk.Bounds.Encapsulate(bounds);
        }

        static Bounds TransformBounds(Bounds local, Matrix4x4 matrix)
        {
            // Use actual mesh extents so tall canopies are not incorrectly culled at screen edges.
            var e = local.extents;
            var a = matrix.MultiplyVector(new Vector3(e.x, 0, 0));
            var b = matrix.MultiplyVector(new Vector3(0, e.y, 0));
            var c = matrix.MultiplyVector(new Vector3(0, 0, e.z));
            var extent = new Vector3(Mathf.Abs(a.x) + Mathf.Abs(b.x) + Mathf.Abs(c.x),
                Mathf.Abs(a.y) + Mathf.Abs(b.y) + Mathf.Abs(c.y), Mathf.Abs(a.z) + Mathf.Abs(b.z) + Mathf.Abs(c.z));
            return new Bounds(matrix.MultiplyPoint3x4(local.center), extent * 2);
        }
    }
}
