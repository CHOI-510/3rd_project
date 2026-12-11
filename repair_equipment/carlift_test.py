"""Set up and verify the car lift in the open Isaac Sim repair world."""

import asyncio
import traceback
from pathlib import Path

import omni.kit.app
import omni.timeline
from omni.physx import get_physx_interface
from isaacsim.core.utils.viewports import set_camera_view
import omni.usd
from pxr import Gf, Sdf, Usd, UsdGeom, UsdPhysics

LIFT = Sdf.Path("/World/car_lift/car_lift")
CAR = Sdf.Path("/World/LiftSonata")
JOINT = LIFT.AppendChild("LiftPrismaticJoint")
TRAVEL = 0.45


def configure(stage):
    body = stage.GetPrimAtPath(LIFT.AppendChild("car_lift_body"))
    carriage = stage.GetPrimAtPath(LIFT.AppendChild("car_lift_carriage"))
    mesh = stage.GetPrimAtPath(carriage.GetPath().AppendChild("car_lift_carriage"))
    assert body and carriage and mesh
    cache = UsdGeom.XformCache()
    body_world = cache.GetLocalToWorldTransform(body)
    carriage_world = cache.GetLocalToWorldTransform(carriage)
    mesh_world = cache.GetLocalToWorldTransform(mesh)
    origin = carriage_world.ExtractTranslation()

    UsdPhysics.RigidBodyAPI.Apply(body).CreateKinematicEnabledAttr(True)
    for child in body.GetChildren():
        if child.IsA(UsdGeom.Mesh):
            UsdPhysics.CollisionAPI.Apply(child)
    UsdPhysics.RigidBodyAPI.Apply(carriage)
    UsdPhysics.MassAPI.Apply(carriage).CreateMassAttr(240.0)

    joint = UsdPhysics.PrismaticJoint.Define(stage, JOINT)
    joint.CreateBody0Rel().SetTargets([body.GetPath()])
    joint.CreateBody1Rel().SetTargets([carriage.GetPath()])
    joint.CreateCollisionEnabledAttr(False)
    for matrix, pos, rot in (
        (body_world, joint.CreateLocalPos0Attr(), joint.CreateLocalRot0Attr()),
        (carriage_world, joint.CreateLocalPos1Attr(), joint.CreateLocalRot1Attr()),
    ):
        pos.Set(Gf.Vec3f(matrix.GetInverse().Transform(origin)))
        rot.Set(Gf.Quatf(matrix.ExtractRotationQuat().GetInverse()))
    joint.CreateAxisAttr("Z")
    joint.CreateLowerLimitAttr(0.0)
    joint.CreateUpperLimitAttr(TRAVEL)
    drive = UsdPhysics.DriveAPI.Apply(joint.GetPrim(), "linear")
    drive.CreateTypeAttr("force")
    drive.CreateStiffnessAttr(400000.0)
    drive.CreateDampingAttr(60000.0)
    drive.CreateMaxForceAttr(50000.0)
    drive.CreateTargetPositionAttr(0.0)
    drive.CreateTargetVelocityAttr(0.0)

    # Fit the contact colliders to the flat tops of the four circular pads.
    points = [
        mesh_world.Transform(Gf.Vec3d(point))
        for point in UsdGeom.Mesh(mesh).GetPointsAttr().Get()
    ]
    pads = []
    for x_sign, y_sign in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
        quadrant = [
            p for p in points
            if (p[0] - origin[0]) * x_sign > 0 and (p[1] - origin[1]) * y_sign > 0.85
        ]
        top = max(p[2] for p in quadrant)
        surface = [p for p in quadrant if p[2] > top - 0.0001]
        x, y = [(min(p[i] for p in surface) + max(p[i] for p in surface)) / 2 for i in (0, 1)]
        pads.append(Gf.Vec3d(x, y, top))
        pad = UsdGeom.Cylinder.Define(stage, carriage.GetPath().AppendChild(f"LiftPad{len(pads)}"))
        pad.CreateAxisAttr("Z")
        pad.CreateRadiusAttr(0.082)
        pad.CreateHeightAttr(0.04)
        pose = Gf.Matrix4d(1).SetTranslate(Gf.Vec3d(x, y, top - 0.02))
        pad.MakeMatrixXform().Set(pose * carriage_world.GetInverse())
        pad.CreateVisibilityAttr("invisible")
        UsdPhysics.CollisionAPI.Apply(pad.GetPrim())

    car = UsdGeom.Xform.Define(stage, CAR)
    car.GetPrim().GetReferences().AddReference("./asset/Sonata_Maintenance_V5.usda", "/Sonata")
    assert stage.GetPrimAtPath(CAR.AppendChild("Body"))
    center = sum(pads, Gf.Vec3d(0)) / len(pads)
    car.ClearXformOpOrder()
    car.AddTranslateOp().Set(Gf.Vec3d(center[0], center[1] + 0.04, center[2] - 0.24 + 0.008))
    car.AddRotateZOp().Set(90.0)

    # Keep the maintenance parts assembled as a single rigid vehicle.
    for part in Usd.PrimRange(car.GetPrim()):
        if part != car.GetPrim() and part.HasAPI(UsdPhysics.RigidBodyAPI):
            part.RemoveAPI(UsdPhysics.RigidBodyAPI)
            part.RemoveAPI(UsdPhysics.MassAPI)
        if part.IsA(UsdGeom.Mesh) and part.HasAPI(UsdPhysics.CollisionAPI):
            if UsdPhysics.MeshCollisionAPI(part).GetApproximationAttr().Get() == "none":
                UsdPhysics.MeshCollisionAPI.Apply(part).CreateApproximationAttr("convexHull")
    UsdPhysics.RigidBodyAPI.Apply(car.GetPrim())
    UsdPhysics.MassAPI.Apply(car.GetPrim()).CreateMassAttr(1500.0)
    return carriage.GetPath(), drive


async def run():
    report = Path("/tmp/carlift_result.txt")
    context = omni.usd.get_context()
    stage = context.get_stage()
    assert Path(stage.GetRootLayer().realPath).name == "repair_world_12.11.usd"
    timeline = omni.timeline.get_timeline_interface()
    app = omni.kit.app.get_app()
    if not timeline.is_stopped():
        timeline.stop()
        await app.next_update_async()
    with Usd.EditContext(stage, stage.GetRootLayer()):
        carriage, drive = configure(stage)
        drive.GetTargetPositionAttr().Set(TRAVEL)
    assert stage.GetRootLayer().Save()
    set_camera_view(eye=(-10.0, -6.8, 4.0), target=(-4.2, 0.5, 1.35))
    context.get_selection().set_selected_prim_paths([str(JOINT)], True)

    def heights():
        cache = UsdGeom.XformCache()
        return tuple(cache.GetLocalToWorldTransform(stage.GetPrimAtPath(path))
                     .ExtractTranslation()[2] for path in (carriage, CAR))

    initial = heights()
    elapsed = 0.0

    def on_step(dt):
        nonlocal elapsed
        elapsed += dt

    subscription = get_physx_interface().subscribe_physics_step_events(on_step)
    timeline.play()
    try:
        for _ in range(720):
            await app.next_update_async()
            if elapsed >= 3.0:
                break
        assert elapsed >= 3.0, elapsed
    finally:
        subscription = None
        timeline.pause()
    poses = [get_physx_interface().get_rigidbody_transformation(str(path))
             for path in (carriage, CAR)]
    assert all(pose["ret_val"] for pose in poses), poses
    raised = tuple(pose["position"][2] for pose in poses)
    travel = tuple(end - start for start, end in zip(initial, raised))
    report.write_text(f"initial={initial}\nraised={raised}\ntravel={travel}\n")
    assert all(0.32 < delta < 0.47 for delta in travel), travel


async def run_and_report():
    try:
        await run()
    except Exception:
        with open("/tmp/carlift_result.txt", "a") as report:
            report.write(traceback.format_exc())
        raise


asyncio.ensure_future(run_and_report())
