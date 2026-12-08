namespace TribeObserver
{
    public interface IWorldStore
    {
        void Save(CivilizationWorld world);
        bool TryLoad(out CivilizationWorld world);
    }
}
