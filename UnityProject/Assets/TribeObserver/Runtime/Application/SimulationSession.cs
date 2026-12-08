using System;

namespace TribeObserver
{
    /// <summary>Application boundary: scheduling and use cases, independent of engine and storage technology.</summary>
    public sealed class SimulationSession
    {
        public const float StepSeconds = .2f;
        public CivilizationWorld World { get; private set; }
        public float Speed { get; private set; } = 1;
        public double PendingSeconds => accumulator;
        readonly IWorldStore store;
        double accumulator;

        public SimulationSession(CivilizationWorld world, IWorldStore store)
        { World = world ?? throw new ArgumentNullException(nameof(world)); this.store = store ?? throw new ArgumentNullException(nameof(store)); }

        public void SetSpeed(float speed)
        {
            if (speed != 0 && speed != 1 && speed != 3) throw new ArgumentOutOfRangeException(nameof(speed));
            Speed = speed;
        }

        public int Advance(float realSeconds)
        {
            if (realSeconds < 0 || float.IsNaN(realSeconds) || float.IsInfinity(realSeconds)) return 0;
            // Bounded catch-up: a suspended tab must not schedule minutes of work in one frame.
            accumulator += Math.Min(realSeconds, .25f) * Speed;
            int ticks = 0;
            while (accumulator + 1e-8 >= StepSeconds)
            { World.Tick(StepSeconds); accumulator -= StepSeconds; ticks++; }
            if (accumulator < 0) accumulator = 0;
            return ticks;
        }

        public void ReplaceWorld(CivilizationWorld world)
        { World = world ?? throw new ArgumentNullException(nameof(world)); accumulator = 0; }
        public void Save() => store.Save(World);
        public bool Load()
        {
            if (!store.TryLoad(out var world) || !WorldSaveMigration.TryUpgrade(world) || !WorldSaveValidator.IsValid(world)) return false;
            ReplaceWorld(world); return true;
        }
    }
}
