using UnityEngine;

namespace TribeObserver
{
    /// <summary>Connects a future reviewed rig to simulation. No animation clips are fabricated here.</summary>
    public sealed class CitizenView : MonoBehaviour
    {
        public int CitizenId;
        Animator animator;
        int activityHash, speedHash;
        bool supportsActivity, supportsSpeed;

        void Awake()
        {
            animator = GetComponentInChildren<Animator>();
            activityHash = Animator.StringToHash("Activity"); speedHash = Animator.StringToHash("Speed");
            if (!animator || !animator.runtimeAnimatorController) return;
            animator.applyRootMotion = false;
            foreach (var parameter in animator.parameters)
            {
                supportsActivity |= parameter.nameHash == activityHash && parameter.type == AnimatorControllerParameterType.Int;
                supportsSpeed |= parameter.nameHash == speedHash && parameter.type == AnimatorControllerParameterType.Float;
            }
        }

        public void Present(CitizenData person, Vector3 groundPosition, float worldSpeed)
        {
            var delta = groundPosition - transform.position;
            delta.y = 0;
            if (delta.sqrMagnitude > .001f && worldSpeed > 0)
                transform.rotation = Quaternion.Slerp(transform.rotation, Quaternion.LookRotation(delta), 1f - Mathf.Exp(-12f * Time.unscaledDeltaTime));
            if (worldSpeed > 0) transform.position = Vector3.Lerp(transform.position, groundPosition, 1f - Mathf.Exp(-14f * Time.unscaledDeltaTime));
            if (!animator || !animator.runtimeAnimatorController) return;
            animator.speed = worldSpeed;
            if (supportsActivity) animator.SetInteger(activityHash, (int)person.Activity);
            if (supportsSpeed) animator.SetFloat(speedHash, person.Activity == CitizenActivity.Walking ? 1f : 0f);
        }
    }
}
