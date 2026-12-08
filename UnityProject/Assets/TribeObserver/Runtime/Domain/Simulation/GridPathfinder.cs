using System;
using System.Collections.Generic;

namespace TribeObserver
{
    /// <summary>Single-threaded BFS service with reusable buffers, visit stamps and a per-tick node budget.</summary>
    public sealed class GridPathfinder
    {
        readonly int[] queue, parent, visited;
        readonly CivilizationWorld world;
        int stamp;
        public int RemainingBudget { get; private set; } = int.MaxValue;
        public int VisitedThisTick { get; private set; }

        public GridPathfinder(CivilizationWorld world)
        {
            this.world = world;
            queue = new int[world.Cells.Length];
            parent = new int[world.Cells.Length];
            visited = new int[world.Cells.Length];
        }

        public void BeginTick(int nodeBudget)
        { RemainingBudget = Math.Max(0, nodeBudget); VisitedThisTick = 0; }

        public bool ToCell(int start, int target, List<int> output, int limit)
            => Search(start, target, 0, output, limit);

        public bool ToResource(int start, bool food, List<int> output, int limit)
            => Search(start, -1, food ? 1 : 2, output, limit);

        bool Search(int start, int target, int resource, List<int> output, int limit)
        {
            output.Clear();
            if (start < 0 || start >= world.Cells.Length || !world.Cells[start].Walkable) return false;
            if (Matches(start, target, resource)) return true;
            if (RemainingBudget == 0) return false;
            if (stamp == int.MaxValue) { Array.Clear(visited, 0, visited.Length); stamp = 0; }
            stamp++;
            int head = 0, tail = 0, count = 0;
            queue[tail++] = start; parent[start] = -1; visited[start] = stamp;
            while (head < tail && count < limit && RemainingBudget > 0)
            {
                int cell = queue[head++]; count++; RemainingBudget--; VisitedThisTick++;
                if (Matches(cell, target, resource))
                {
                    for (int at = cell; parent[at] != -1; at = parent[at]) output.Add(at);
                    output.Reverse(); return true;
                }
                int x = cell % world.Width, z = cell / world.Width;
                if (x > 0) Enqueue(cell, cell - 1, ref tail);
                if (x + 1 < world.Width) Enqueue(cell, cell + 1, ref tail);
                if (z > 0) Enqueue(cell, cell - world.Width, ref tail);
                if (z + 1 < world.Height) Enqueue(cell, cell + world.Width, ref tail);
            }
            return false;
        }

        bool Matches(int cell, int target, int resource)
            => resource == 1 ? world.Cells[cell].Food > 0 : resource == 2 ? world.Cells[cell].Wood > 0 : cell == target;

        void Enqueue(int from, int next, ref int tail)
        {
            if (visited[next] == stamp || !world.Cells[next].Walkable ||
                Math.Abs(world.Cells[from].Height - world.Cells[next].Height) > world.CellSize * .7f) return;
            visited[next] = stamp; parent[next] = from; queue[tail++] = next;
        }
    }
}
