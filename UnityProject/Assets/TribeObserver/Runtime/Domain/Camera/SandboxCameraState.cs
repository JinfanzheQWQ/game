using System;

namespace TribeObserver
{
    /// <summary>Engine-independent camera state; angles are degrees and distances are world units.</summary>
    [Serializable]
    public sealed class SandboxCameraState
    {
        public float FocusX, FocusZ;
        public float Yaw = 0f, Pitch = 72f, Distance = 160f;
        public float MinX = -300f, MaxX = 300f, MinZ = -300f, MaxZ = 300f;
        public float MinDistance = 12f, MaxDistance = 340f;
        public float MinPitch = 55f, MaxPitch = 85f;

        public void SetFocus(float x, float z)
        {
            if (!Finite(x) || !Finite(z)) return;
            FocusX = Clamp(x, MinX, MaxX);
            FocusZ = Clamp(z, MinZ, MaxZ);
        }

        public void Pan(float worldX, float worldZ) => SetFocus(FocusX + worldX, FocusZ + worldZ);

        public void Orbit(float yawDelta, float pitchDelta)
        {
            if (!Finite(yawDelta) || !Finite(pitchDelta)) return;
            Yaw = Repeat(Yaw + yawDelta, 360f);
            Pitch = Clamp(Pitch + pitchDelta, MinPitch, MaxPitch);
        }

        /// <summary>Positive amount pulls in. Exponential zoom has the same feel at every scale.</summary>
        public void Zoom(float amount)
        {
            if (!Finite(amount)) return;
            Distance = Clamp(Distance * (float)Math.Exp(-Clamp(amount, -10f, 10f)), MinDistance, MaxDistance);
        }

        public void Validate()
        {
            if (MinX > MaxX || MinZ > MaxZ || MinDistance <= 0 || MaxDistance < MinDistance ||
                MinPitch <= 0 || MaxPitch >= 90 || MinPitch > MaxPitch)
                throw new ArgumentException("Invalid sandbox camera bounds.");
            if (!Finite(FocusX) || !Finite(FocusZ) || !Finite(Yaw) || !Finite(Pitch) || !Finite(Distance))
                throw new ArgumentException("Camera state must contain finite numbers.");
            SetFocus(FocusX, FocusZ);
            Orbit(0, 0);
            Zoom(0);
        }

        public static float SignedAngleDelta(float previousDegrees, float currentDegrees)
            => Repeat(currentDegrees - previousDegrees + 180f, 360f) - 180f;

        static float Repeat(float value, float length) => value - (float)Math.Floor(value / length) * length;
        static float Clamp(float value, float min, float max) => Math.Min(max, Math.Max(min, value));
        static bool Finite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);
    }
}
