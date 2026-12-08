using System;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
#if ENABLE_INPUT_SYSTEM && !ENABLE_LEGACY_INPUT_MANAGER
using UnityEngine.InputSystem;
#endif

namespace TribeObserver
{
    [DisallowMultipleComponent, RequireComponent(typeof(Camera))]
    public sealed class SandboxCameraController : MonoBehaviour
    {
        public SandboxCameraState State = new SandboxCameraState();
        [SerializeField] float rotationSensitivity = .23f;
        [SerializeField] float smoothing = 14f;
        [SerializeField] float dragThreshold = 10f;
        [SerializeField] LayerMask terrainMask = 1 << 8;
        [SerializeField] LayerMask selectionMask = ~(1 << 8);

        public event Action<GameObject> Selected;
        public event Action<Vector3> GroundSelected;
        public Transform Following { get; private set; }
        public string InputHint => "拖动平移 · 右键拖动旋转 · 滚轮缩放 · Q/E 旋转\n触屏：单指平移 · 双指捏合缩放 / 扭转视角";
        Camera view;
        Terrain terrain;
        EventSystem cachedEventSystem;
        PointerEventData pointerData;
        GameObject lastSelectedUI;
        bool hasKeyboardFocus;
        int lastUIFrame = -1;
        Vector2 lastUIPosition;
        bool lastUIResult;
        Vector2 last, press, lastMidpoint;
        float lastGap, lastAngle, lastTouchTime = -1f;
        int previousTouchCount, firstId = -1, secondId = -1;
        bool dragging, gestureBlocked, multiUsed, mouseOwned, rotateOwned;
        readonly List<RaycastResult> uiHits = new List<RaycastResult>();

        struct Finger { public int id; public Vector2 position; }
        readonly List<Finger> fingers = new List<Finger>(5);

        void Awake()
        {
            view = GetComponent<Camera>();
            terrain = Terrain.activeTerrain;
            State.Validate();
            ApplyPose(true);
        }

        void OnDisable() => ResetGesture();
        void OnApplicationFocus(bool focused) { if (!focused) ResetGesture(); }

        public void Follow(Transform target)
        {
            Following = target;
            if (target) State.SetFocus(target.position.x, target.position.z);
        }

        public void GoTo(Vector3 point, float distance = -1f)
        {
            Following = null;
            State.SetFocus(point.x, point.z);
            if (distance > 0) State.Distance = Mathf.Clamp(distance, State.MinDistance, State.MaxDistance);
        }

        public void RotateBy(float degrees) { Following = null; State.Orbit(degrees, 0); }
        public void ZoomBy(float amount) => State.Zoom(amount);

        void Update()
        {
            ReadFingers();
            if (fingers.Count > 0 || previousTouchCount > 0)
            {
                lastTouchTime = Time.unscaledTime;
                HandleTouch();
            }
            else if (Time.unscaledTime - lastTouchTime > .25f) HandleDesktop();
        }

        void LateUpdate()
        {
            if (Following) State.SetFocus(Following.position.x, Following.position.z);
            ApplyPose(false);
        }

        void HandleTouch()
        {
            int count = fingers.Count;
            if (count == 0)
            {
                if (previousTouchCount == 1 && !gestureBlocked && !dragging && !multiUsed) Select(last);
                ResetGesture();
                return;
            }
            if (previousTouchCount == 0)
            {
                gestureBlocked = false;
                foreach (var finger in fingers) gestureBlocked |= OverUI(finger.position);
                dragging = multiUsed = false;
            }
            // Any finger introduced on UI cedes the complete gesture to the UI, until all fingers lift.
            if (count > previousTouchCount)
                foreach (var finger in fingers) gestureBlocked |= OverUI(finger.position);
            if (count > 2) { gestureBlocked = true; multiUsed = true; }

            if (count == 1)
            {
                var finger = fingers[0];
                if (previousTouchCount != 1 || firstId != finger.id)
                {
                    last = press = finger.position;
                    firstId = finger.id;
                }
                else if (!gestureBlocked)
                {
                    if (Vector2.Distance(press, finger.position) > PixelThreshold) dragging = true;
                    if (dragging) Pan(last, finger.position);
                    last = finger.position;
                }
            }
            else if (count == 2)
            {
                multiUsed = true;
                var a = fingers[0]; var b = fingers[1];
                var mid = (a.position + b.position) * .5f;
                var axis = b.position - a.position;
                float gap = axis.magnitude;
                float angle = Mathf.Atan2(axis.y, axis.x) * Mathf.Rad2Deg;
                if (!gestureBlocked && previousTouchCount == 2 && a.id == firstId && b.id == secondId)
                {
                    Pan(lastMidpoint, mid);
                    if (lastGap > 8f && gap > 8f)
                    {
                        State.Zoom(Mathf.Log(gap / lastGap));
                        State.Orbit(-SandboxCameraState.SignedAngleDelta(lastAngle, angle), 0);
                    }
                }
                firstId = a.id; secondId = b.id;
                lastMidpoint = mid; lastGap = gap; lastAngle = angle;
            }
            previousTouchCount = count;
        }

        float PixelThreshold => dragThreshold * Mathf.Max(1f, Screen.dpi / 160f);

        void HandleDesktop()
        {
            Vector2 position; bool leftDown, leftHeld, leftUp, rightDown, rightHeld; float scroll;
            Vector2 keyboard; float orbit;
#if ENABLE_INPUT_SYSTEM && !ENABLE_LEGACY_INPUT_MANAGER
            var mouse = Mouse.current;
            position = mouse != null ? mouse.position.ReadValue() : Vector2.zero;
            leftDown = mouse != null && mouse.leftButton.wasPressedThisFrame;
            leftHeld = mouse != null && mouse.leftButton.isPressed;
            leftUp = mouse != null && mouse.leftButton.wasReleasedThisFrame;
            rightDown = mouse != null && mouse.rightButton.wasPressedThisFrame;
            rightHeld = mouse != null && mouse.rightButton.isPressed;
            scroll = mouse != null ? mouse.scroll.ReadValue().y / 120f : 0;
            var keys = Keyboard.current;
            keyboard = keys == null ? Vector2.zero : new Vector2(
                (keys.dKey.isPressed || keys.rightArrowKey.isPressed ? 1 : 0) - (keys.aKey.isPressed || keys.leftArrowKey.isPressed ? 1 : 0),
                (keys.wKey.isPressed || keys.upArrowKey.isPressed ? 1 : 0) - (keys.sKey.isPressed || keys.downArrowKey.isPressed ? 1 : 0));
            orbit = keys == null ? 0 : (keys.eKey.isPressed ? 1 : 0) - (keys.qKey.isPressed ? 1 : 0);
#else
            position = Input.mousePosition;
            leftDown = Input.GetMouseButtonDown(0); leftHeld = Input.GetMouseButton(0); leftUp = Input.GetMouseButtonUp(0);
            rightDown = Input.GetMouseButtonDown(1); rightHeld = Input.GetMouseButton(1);
            scroll = Input.mouseScrollDelta.y;
            keyboard = new Vector2((Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow) ? 1 : 0) - (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow) ? 1 : 0),
                (Input.GetKey(KeyCode.W) || Input.GetKey(KeyCode.UpArrow) ? 1 : 0) - (Input.GetKey(KeyCode.S) || Input.GetKey(KeyCode.DownArrow) ? 1 : 0));
            orbit = (Input.GetKey(KeyCode.E) ? 1 : 0) - (Input.GetKey(KeyCode.Q) ? 1 : 0);
#endif
            if (leftDown) { mouseOwned = !OverUI(position); press = last = position; dragging = false; }
            if (rightDown) { rotateOwned = !OverUI(position); last = position; mouseOwned = false; }
            if (rightHeld && rotateOwned)
            {
                Following = null;
                var delta = position - last;
                State.Orbit(delta.x * rotationSensitivity, -delta.y * rotationSensitivity);
                last = position;
            }
            else if (leftHeld && mouseOwned)
            {
                if (Vector2.Distance(press, position) > PixelThreshold) dragging = true;
                if (dragging) Pan(last, position);
                last = position;
            }
            if (leftUp)
            {
                if (mouseOwned && !dragging && !OverUI(position)) Select(position);
                mouseOwned = false;
            }
            if (!rightHeld) rotateOwned = false;
            if (!OverUI(position)) State.Zoom(scroll * .12f);
            if (UIHasKeyboardFocus()) return;
            if (keyboard.sqrMagnitude > 0)
            {
                Following = null;
                var delta = Quaternion.Euler(0, State.Yaw, 0) * new Vector3(keyboard.normalized.x, 0, keyboard.normalized.y);
                State.Pan(delta.x * State.Distance * .6f * Time.unscaledDeltaTime, delta.z * State.Distance * .6f * Time.unscaledDeltaTime);
            }
            if (Mathf.Abs(orbit) > 0) { Following = null; State.Orbit(orbit * 70f * Time.unscaledDeltaTime, 0); }
        }

        void Pan(Vector2 from, Vector2 to)
        {
            if ((to - from).sqrMagnitude < .0001f) return;
            Following = null;
            var plane = new Plane(Vector3.up, Focus());
            var rayA = view.ScreenPointToRay(from); var rayB = view.ScreenPointToRay(to);
            if (plane.Raycast(rayA, out float a) && plane.Raycast(rayB, out float b))
            {
                var delta = rayA.GetPoint(a) - rayB.GetPoint(b);
                State.Pan(delta.x, delta.z);
            }
        }

        Vector3 Focus()
        {
            var position = new Vector3(State.FocusX, 0, State.FocusZ);
            if (terrain) position.y = terrain.SampleHeight(position) + terrain.transform.position.y;
            return position;
        }

        void ApplyPose(bool immediate)
        {
            var focus = Focus();
            var rotation = Quaternion.Euler(State.Pitch, State.Yaw, 0);
            var desired = focus - rotation * Vector3.forward * State.Distance;
            var origin = focus + Vector3.up * 2f;
            var toward = desired - origin;
            if (Physics.SphereCast(origin, .7f, toward.normalized, out var hit, toward.magnitude, terrainMask, QueryTriggerInteraction.Ignore))
                desired = origin + toward.normalized * Mathf.Max(1f, hit.distance - .3f);
            float blend = immediate ? 1f : 1f - Mathf.Exp(-smoothing * Time.unscaledDeltaTime);
            transform.position = Vector3.Lerp(transform.position, desired, blend);
            transform.rotation = Quaternion.Slerp(transform.rotation, rotation, blend);
        }

        void Select(Vector2 position)
        {
            if (OverUI(position)) return;
            if (Physics.Raycast(view.ScreenPointToRay(position), out var hit, view.farClipPlane, selectionMask | terrainMask, QueryTriggerInteraction.Ignore))
            {
                GroundSelected?.Invoke(hit.point);
                Selected?.Invoke((terrainMask.value & (1 << hit.collider.gameObject.layer)) != 0 ? null : hit.collider.gameObject);
            }
            else Selected?.Invoke(null);
        }

        bool OverUI(Vector2 position)
        {
            if (!EventSystem.current) return false;
            if (lastUIFrame == Time.frameCount && lastUIPosition == position) return lastUIResult;
            if (cachedEventSystem != EventSystem.current)
            { cachedEventSystem = EventSystem.current; pointerData = new PointerEventData(cachedEventSystem); }
            pointerData.Reset(); pointerData.position = position;
            uiHits.Clear(); cachedEventSystem.RaycastAll(pointerData, uiHits);
            lastUIFrame = Time.frameCount; lastUIPosition = position; lastUIResult = false;
            // Physics raycasters may share the event system. Only Canvas/UI hits own the camera gesture.
            foreach (var hit in uiHits)
                if (hit.gameObject.GetComponentInParent<Canvas>()) { lastUIResult = true; break; }
            return lastUIResult;
        }

        bool UIHasKeyboardFocus()
        {
            var selected = EventSystem.current ? EventSystem.current.currentSelectedGameObject : null;
            if (lastSelectedUI != selected)
            {
                lastSelectedUI = selected;
                hasKeyboardFocus = selected && (selected.GetComponent("InputField") || selected.GetComponent("TMP_InputField"));
            }
            return hasKeyboardFocus;
        }

        void ResetGesture()
        {
            previousTouchCount = 0; firstId = secondId = -1;
            dragging = gestureBlocked = multiUsed = mouseOwned = rotateOwned = false;
        }

        void ReadFingers()
        {
            fingers.Clear();
#if ENABLE_INPUT_SYSTEM && !ENABLE_LEGACY_INPUT_MANAGER
            if (Touchscreen.current == null) return;
            foreach (var touch in Touchscreen.current.touches)
            {
                if (touch.phase.ReadValue() == UnityEngine.InputSystem.TouchPhase.Canceled) gestureBlocked = true;
                if (touch.press.isPressed) fingers.Add(new Finger { id = touch.touchId.ReadValue(), position = touch.position.ReadValue() });
            }
#else
            for (int i = 0; i < Input.touchCount; i++)
            {
                var touch = Input.GetTouch(i);
                if (touch.phase == TouchPhase.Canceled) gestureBlocked = true;
                if (touch.phase != TouchPhase.Ended && touch.phase != TouchPhase.Canceled)
                    fingers.Add(new Finger { id = touch.fingerId, position = touch.position });
            }
#endif
            fingers.Sort((a, b) => a.id.CompareTo(b.id));
        }
    }
}
