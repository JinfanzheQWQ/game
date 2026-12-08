using System;

namespace TribeObserver
{
    public enum TreeStage { Standing, Felled, Stump }

    /// <summary>A persistent tree at its owning cell. Timber stays on the ground until collected.</summary>
    [Serializable]
    public sealed class TreeData
    {
        public const float FellingWork = 7.5f;
        public float WorkRemaining = FellingWork;
        public int WoodRemaining = 20;
        public TreeStage Stage => WorkRemaining > 0 ? TreeStage.Standing :
            WoodRemaining > 0 ? TreeStage.Felled : TreeStage.Stump;
    }
}
