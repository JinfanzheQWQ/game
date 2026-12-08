using UnityEngine;

namespace TribeObserver
{
    /// <summary>Unity composition root. Wires application, persistence, terrain adapter and presentation.</summary>
    [RequireComponent(typeof(WorldPresenter), typeof(WorldResourcePresenter))]
    public sealed class SandboxSimulation : MonoBehaviour
    {
        [SerializeField] int seed = 1701;
        [SerializeField] int initialPopulation = 36;
        [SerializeField] float waterHeight = 5f;
        SimulationSession session;
        WorldPresenter presenter;
        WorldResourcePresenter resources;
        Terrain terrain;
        float autosaveClock, lastSavedTime = -1;
        public CivilizationWorld World => session?.World;
        public bool AutomaticSavingEnabled { get; set; } = true;
        public float Speed => session == null ? 1 : session.Speed;
        public bool ProductionArtAssigned => presenter && presenter.ProductionArtAssigned && resources && resources.ProductionArtAssigned;

        void Start()
        {
            terrain = Terrain.activeTerrain;
            presenter = GetComponent<WorldPresenter>();
            resources = GetComponent<WorldResourcePresenter>();
            session = new SimulationSession(UnityWorldFactory.Create(terrain, seed, initialPopulation, waterHeight), new PlayerPrefsWorldStore());
            presenter.Rebuild(session.World, terrain);
            resources.Bind(session.World, terrain);
        }

        public void SetSpeed(float speed) => session?.SetSpeed(speed);
        public void NewWorld()
        {
            if (session == null) return;
            session.ReplaceWorld(UnityWorldFactory.Create(terrain, seed, initialPopulation, waterHeight));
            autosaveClock = 0; lastSavedTime = -1;
            presenter.Rebuild(session.World, terrain);
            resources.Bind(session.World, terrain);
        }

        void Update()
        {
            if (session == null) return;
            session.Advance(Time.unscaledDeltaTime);
            presenter.Render(session.World, session.Speed);
            autosaveClock += Time.unscaledDeltaTime;
            if (AutomaticSavingEnabled && autosaveClock >= 60f) { autosaveClock = 0; Save(); }
        }

        public void Save()
        {
            if (session == null || session.World.Time == lastSavedTime) return;
            session.Save(); lastSavedTime = session.World.Time;
        }

        public bool Load()
        {
            if (session == null || !session.Load()) return false;
            presenter.Rebuild(session.World, terrain);
            resources.Bind(session.World, terrain);
            lastSavedTime = session.World.Time; return true;
        }

        void OnApplicationPause(bool paused) { if (paused && AutomaticSavingEnabled) Save(); }
        void OnApplicationQuit() { if (AutomaticSavingEnabled) Save(); }
    }
}
