using System;
using System.Collections.Generic;

namespace TribeObserver
{
    public enum CitizenActivity { SeekingFood, GatheringFood, GatheringWood, Walking, Building, Resting, CollectingWood, DeliveringMaterials }

    [Serializable] public sealed class WorldCell
    {
        public float Height;
        public bool Walkable;
        public int Food;
        public TreeData Tree;
        public int Wood => Tree == null ? 0 : Tree.WoodRemaining;
    }

    [Serializable] public sealed class CitizenData
    {
        public int Id, Appearance, Cell, Target = -1, Settlement = -1;
        public string Name;
        public float X, Z, Hunger = .8f, Work, Contribution;
        public int Food = 2, Wood;
        public CitizenActivity Activity;
        public CitizenActivity ArrivalActivity;
        public List<int> Route = new List<int>();
        public int RouteIndex;
    }

    [Serializable] public sealed class SettlementData
    {
        public int Id, Cell, Timber, Food, Shelters, Leader = -1;
        public float Construction, FoundedAt, LastElection; // Construction retained only for v2 migration.
        [NonSerialized] public float NextPlotSearch;
        [NonSerialized] internal List<int> PlanningRoute;
        public bool SharedGranary;
        public List<int> Members = new List<int>();
    }

    [Serializable] public sealed class HistoryEvent
    {
        public float Time;
        public string Text;
        public int Cell;
    }

    /// <summary>Prototype simulation. No camera, renderer, wall clock, or Unity dependency.</summary>
    [Serializable] public sealed class CivilizationWorld
    {
        public int SaveVersion = 3, Width, Height;
        public float CellSize = 5f, Time;
        public WorldCell[] Cells;
        public List<CitizenData> Citizens = new List<CitizenData>();
        public List<SettlementData> Settlements = new List<SettlementData>();
        public List<ShelterData> ShelterSites = new List<ShelterData>();
        public List<HistoryEvent> History = new List<HistoryEvent>();
        public float SocietyClock, GrowthClock;
        public int CitizenCursor, StructureRevision;
        [NonSerialized] GridPathfinder pathfinder;
        [NonSerialized] int[] electionVotes;
        [field: NonSerialized] public event Action<int> TreeChanged;
        internal void NotifyTreeChanged(int cell) => TreeChanged?.Invoke(cell);
        internal GridPathfinder Pathfinder => pathfinder ?? (pathfinder = new GridPathfinder(this));

        public CivilizationWorld() { }
        public CivilizationWorld(int width, int height, float cellSize, WorldCell[] cells)
        {
            if (width < 2 || height < 2 || cells == null || cells.Length != width * height || cellSize <= 0)
                throw new ArgumentException("Invalid world grid.");
            Width = width; Height = height; CellSize = cellSize; Cells = cells;
        }

        public void AddCitizen(int cell, int appearance)
        {
            if (!Valid(cell) || !Cells[cell].Walkable) throw new ArgumentException("Citizen needs walkable ground.");
            int id = Citizens.Count;
            Citizens.Add(new CitizenData { Id = id, Name = "旅人 " + (id + 1), Cell = cell, Appearance = appearance,
                X = CellX(cell), Z = CellZ(cell), Activity = CitizenActivity.SeekingFood });
        }

        public float CellX(int cell) => (cell % Width - (Width - 1) * .5f) * CellSize;
        public float CellZ(int cell) => (cell / Width - (Height - 1) * .5f) * CellSize;
        public int CellAt(float x, float z)
        {
            int ix = Math.Max(0, Math.Min(Width - 1, (int)Math.Round(x / CellSize + (Width - 1) * .5f)));
            int iz = Math.Max(0, Math.Min(Height - 1, (int)Math.Round(z / CellSize + (Height - 1) * .5f)));
            return iz * Width + ix;
        }

        public void Tick(float deltaTime)
        {
            if (deltaTime <= 0 || deltaTime > 1f || float.IsNaN(deltaTime))
                throw new ArgumentOutOfRangeException(nameof(deltaTime), "Use fixed steps between 0 and 1 second.");
            Time += deltaTime;
            Pathfinder.BeginTick(4096);
            // Rotate priority so residents later in the list cannot be starved by the pathfinding budget.
            for (int i = 0; i < Citizens.Count; i++) TickCitizen(Citizens[(CitizenCursor + i) % Citizens.Count], deltaTime);
            if (Citizens.Count > 0) CitizenCursor = (CitizenCursor + 1) % Citizens.Count;
            SocietyClock += deltaTime;
            if (SocietyClock >= 5f) { SocietyClock -= 5f; TickSociety(); }
            GrowthClock += deltaTime;
            if (GrowthClock >= 30f)
            {
                GrowthClock -= 30f;
                foreach (var cell in Cells) if (cell.Walkable && cell.Food > 0 && cell.Food < 20) cell.Food++;
            }
        }

        void TickCitizen(CitizenData p, float dt)
        {
            p.Hunger = Math.Max(0, p.Hunger - dt * .004f);
            if (p.Hunger < .55f && p.Food > 0) { p.Food--; p.Hunger = Math.Min(1, p.Hunger + .4f); }
            if (p.Activity == CitizenActivity.Walking)
            {
                if (p.Hunger < .15f && p.Food == 0 && p.ArrivalActivity != CitizenActivity.GatheringFood)
                { p.Route.Clear(); p.RouteIndex = 0; p.Activity = CitizenActivity.SeekingFood; p.Target = -1; return; }
                Move(p, dt); return;
            }
            var home = p.Settlement >= 0 ? Settlements[p.Settlement] : null;
            if (home != null && p.Cell == home.Cell)
            {
                if (p.Wood > 0 && p.Activity != CitizenActivity.DeliveringMaterials) { home.Timber += p.Wood; p.Contribution += p.Wood; p.Wood = 0; }
                if (home.SharedGranary && p.Food > 3)
                { int amount = p.Food - 3; home.Food += amount; p.Contribution += amount; p.Food -= amount; }
                if (home.SharedGranary && p.Food < 2 && home.Food > 0)
                { int amount = Math.Min(2 - p.Food, home.Food); p.Food += amount; home.Food -= amount; }
            }

            if (p.Activity == CitizenActivity.GatheringWood || p.Activity == CitizenActivity.CollectingWood)
            {
                WoodHarvestSystem.Tick(this, p, dt);
                return;
            }

            if (p.Activity == CitizenActivity.GatheringFood)
            {
                p.Work += dt;
                if (p.Work < 2.5f) return;
                p.Work = 0;
                var cell = Cells[p.Cell];
                if (p.Activity == CitizenActivity.GatheringFood && cell.Food > 0) { cell.Food--; p.Food++; }
                else { p.Activity = CitizenActivity.Resting; return; }
                if (p.Food >= 6 || p.Wood >= 4 || p.Hunger < .25f) p.Activity = CitizenActivity.Resting;
                return;
            }

            if (p.Activity == CitizenActivity.Building || p.Activity == CitizenActivity.DeliveringMaterials)
            {
                ShelterConstruction.Tick(this, p, home, dt);
                return;
            }

            // Needs, inventory and local conditions determine the next task.
            if (p.Food < 2 || p.Hunger < .3f)
            {
                if (home != null && home.SharedGranary && home.Food > 0 && p.Cell != home.Cell &&
                    SetDestination(p, home.Cell, CitizenActivity.Resting)) return;
                if (FindResource(p, true)) return;
            }
            if (home == null)
            {
                if (p.Wood < 4 && FindResource(p, false)) return;
                if (p.Wood >= 4) { TrySettle(p); return; }
            }
            else
            {
                if (p.Wood > 0 || (home.SharedGranary && p.Food > 3))
                { if (p.Cell != home.Cell && SetDestination(p, home.Cell, CitizenActivity.Resting)) return; }
                if (home.Shelters < (home.Members.Count + 2) / 3)
                {
                    if (ShelterConstruction.Assign(this, p, home)) return;
                    if (p.Wood < 4 && FindResource(p, false)) return;
                }
                if (home.SharedGranary && home.Food < home.Members.Count * 3 && p.Food < 6 && FindResource(p, true)) return;
            }
            if (p.Food < 5 && FindResource(p, true)) return;
            p.Activity = CitizenActivity.Resting;
        }

        void TrySettle(CitizenData p)
        {
            foreach (var s in Settlements)
            {
                if (DistanceSquared(p.Cell, s.Cell) <= 14 * 14 && SetDestination(p, s.Cell, CitizenActivity.Resting))
                { p.Settlement = s.Id; s.Members.Add(p.Id); return; }
            }
            if (Pathfinder.RemainingBudget == 0) return;
            int neighbours = 0;
            foreach (var other in Citizens) if (other.Id != p.Id && DistanceSquared(p.Cell, other.Cell) < 12 * 12) neighbours++;
            if (neighbours < 2) { p.Activity = CitizenActivity.Resting; return; }
            // The group forms where people have actually gathered. Nothing is pre-built.
            var settlement = new SettlementData { Id = Settlements.Count, Cell = p.Cell, FoundedAt = Time };
            settlement.Members.Add(p.Id); p.Settlement = settlement.Id;
            Settlements.Add(settlement); StructureRevision++;
            Record(p.Cell, "几名旅人在资源附近开始合作，形成一处新聚落。");
            p.Activity = CitizenActivity.Resting;
        }

        void TickSociety()
        {
            foreach (var s in Settlements)
            {
                if (s.Members.Count < 4 || s.Shelters == 0 || Time - s.FoundedAt < 40f) continue;
                if (s.Leader < 0 || Time - s.LastElection > 180f)
                {
                    if (electionVotes == null || electionVotes.Length < Citizens.Count) electionVotes = new int[Citizens.Count];
                    Array.Clear(electionVotes, 0, electionVotes.Length);
                    foreach (int voterId in s.Members)
                    {
                        var voter = Citizens[voterId]; int choice = -1; float best = float.MinValue;
                        foreach (int candidateId in s.Members)
                        {
                            var candidate = Citizens[candidateId];
                            // Contribution carries most weight; a stable individual preference breaks ties.
                            float preference = ((voter.Id * 17 + candidate.Id * 13) % 11) * .15f;
                            float score = candidate.Contribution + preference;
                            if (score > best) { best = score; choice = candidateId; }
                        }
                        electionVotes[choice]++;
                    }
                    int elected = -1, support = -1;
                    foreach (int candidate in s.Members)
                        if (electionVotes[candidate] > support) { elected = candidate; support = electionVotes[candidate]; }
                    if (s.Leader != elected)
                        Record(s.Cell, Citizens[elected].Name + " 因合作贡献获得 " + support + " 票，被推举为首领。");
                    s.Leader = elected; s.LastElection = Time;
                }
                if (!s.SharedGranary && s.Leader >= 0)
                {
                    int supporters = 0;
                    foreach (int member in s.Members)
                    {
                        var p = Citizens[member];
                        if (p.Food < 3 || p.Contribution >= 4) supporters++;
                    }
                    if (supporters > s.Members.Count / 2)
                    {
                        s.SharedGranary = true;
                        Record(s.Cell, "多数成员支持共同储粮：余粮交入公仓，缺粮者可领取。");
                    }
                }
            }
        }

        void Move(CitizenData p, float dt)
        {
            float remaining = dt * (p.Hunger > .1f ? 3.2f : 1.8f);
            while (remaining > 0 && p.RouteIndex < p.Route.Count)
            {
                int next = p.Route[p.RouteIndex];
                float dx = CellX(next) - p.X, dz = CellZ(next) - p.Z;
                float distance = (float)Math.Sqrt(dx * dx + dz * dz);
                if (distance <= remaining)
                { p.X = CellX(next); p.Z = CellZ(next); p.Cell = next; p.RouteIndex++; remaining -= distance; }
                else { p.X += dx / distance * remaining; p.Z += dz / distance * remaining; remaining = 0; }
            }
            if (p.RouteIndex >= p.Route.Count)
            { p.Activity = p.ArrivalActivity; p.Work = 0; p.Target = -1; p.Route.Clear(); p.RouteIndex = 0; }
        }

        bool FindResource(CitizenData p, bool food)
        {
            bool found = Pathfinder.ToResource(p.Cell, food, p.Route, 1600);
            return AssignRoute(p, found, food ? CitizenActivity.GatheringFood : CitizenActivity.GatheringWood);
        }

        internal bool SetDestination(CitizenData p, int target, CitizenActivity arrival)
            => AssignRoute(p, Pathfinder.ToCell(p.Cell, target, p.Route, Cells.Length), arrival);

        bool AssignRoute(CitizenData p, bool found, CitizenActivity arrival)
        {
            if (!found) return false;
            p.RouteIndex = 0; p.Work = 0; p.ArrivalActivity = arrival;
            p.Target = p.Route.Count > 0 ? p.Route[p.Route.Count - 1] : p.Cell;
            p.Activity = p.Route.Count > 0 ? CitizenActivity.Walking : arrival;
            return true;
        }

        /// <summary>Convenience API for tools/tests. Runtime residents reuse their own route list.</summary>
        public List<int> FindPath(int start, int target, int maxVisited)
        {
            var route = new List<int>();
            return Pathfinder.ToCell(start, target, route, maxVisited) ? route : null;
        }

        int DistanceSquared(int a, int b)
        { int x = a % Width - b % Width, z = a / Width - b / Width; return x * x + z * z; }
        bool Valid(int cell) => cell >= 0 && cell < Cells.Length;
        internal void Record(int cell, string message)
        {
            History.Add(new HistoryEvent { Cell = cell, Time = Time, Text = message });
            if (History.Count > 200) History.RemoveAt(0);
        }
    }
}
