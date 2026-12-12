import csv, os, sys, time
sys.path.insert(0, 'isaacpjt/repair_shop')
import run_sim as sim
import omni.usd
import rclpy
from pxr import UsdPhysics
from omni.physx import get_physx_interface
from equipment_link import EquipmentRunner, spawn_equipment
from std_msgs.msg import String
cfg=sim.load_config()
cfg['spawn_from_config'] = os.environ.get('ISSUE22_TWO') == '1'
cfg['robots'] = cfg['robots'][:2 if cfg['spawn_from_config'] else 1]
world=sim.spawn_world(cfg)
stage=omni.usd.get_context().get_stage()
equip=spawn_equipment(cfg['equipment'])
world.reset()
arms=[sim.RobotArm(world,r,cfg) for r in cfg['robots']]
runners={k:EquipmentRunner(k,c) for k,c in equip.items()}
node=rclpy.create_node('issue22_verify')
pubs={k:node.create_publisher(String,f'/{k}/equip_cmd',10) for k in equip}
results={}
def receive(k,msg):
    data=msg.data.split()
    print('VERIFY ROS', time.time(), k, msg.data, flush=True)
    if data[1]!='phase': results[data[0]]=data[1:]
subs=[node.create_subscription(String,f'/{k}/equip_result',lambda m,k=k:receive(k,m),10) for k in equip]
physics=get_physx_interface()
joints={k:r.motion._bind_joint() for k,r in runners.items()}
body_paths={k:[p[0] for p in j.frames] for k,j in joints.items()}
car_path='/World/Equipment/lift_1/Car'
last=0.0
step_count=0
started=time.monotonic()
prev={}
def z(path):
    pose=physics.get_rigidbody_transformation(path)
    assert pose['ret_val'],path
    return list(pose['position'])
def step():
    global last, step_count
    world.step(render=True)
    step_count+=1
    for arm in arms: arm.step()
    for runner in runners.values(): runner.step(world.current_time)
    for _ in equip: rclpy.spin_once(node,timeout_sec=0)
    now=time.monotonic()-started
    if now-last >= .15:
        last=now
        for k,j in joints.items():
            q=j.position()
            qs,ts=prev.get(k,(q,world.current_time))
            qd=(q-qs)/(world.current_time-ts) if world.current_time>ts else ''
            prev[k]=q,world.current_time
            target=j.drive.GetTargetPositionAttr().Get()
            writer.writerow([time.time(),now,world.current_time,k,target,q,qd,target-q,*z(body_paths[k][1]),*z(car_path),step_count])
        file.flush()
def until(done, timeout):
    deadline=time.monotonic()+timeout
    while not done() and time.monotonic()<deadline:
        step()
    assert done(), f'test watchdog; responses={results}'
def command(k,cid,op):
    print('VERIFY SEND',time.time(),world.current_time,k,cid,op,flush=True)
    pubs[k].publish(String(data=f'{cid} {op}'))
def expect(commands):
    for k,cid,op in commands: command(k,cid,op)
    until(lambda: all(cid in results for _,cid,_ in commands),35)
    for k,cid,op in commands:
        assert results[cid]==['ok'],(cid,results[cid])
        q=joints[k].position()
        assert abs(q-(.45 if op=='raise' else 0))<.01,(cid,q)
        print('VERIFY AT',cid,op,k,world.current_time,q,z(body_paths[k][1]),z(car_path),flush=True)
with open(os.environ['ISSUE22_CSV'],'x',newline='') as file:
    writer=csv.writer(file)
    writer.writerow('unix_s,wall_s,sim_s,lift,target_m,q_m,qd_m_s,error_m,carriage_x_m,carriage_y_m,carriage_z_m,car_x_m,car_y_m,car_z_m,render_steps'.split(','))
    try:
        world.play()
        until(lambda: world.current_time>2 and all(p.get_subscription_count() for p in pubs.values()),20)
        print('VERIFY ROBOTS',[a.rcfg['name'] for a in arms],flush=True)
        initial_car=z(car_path)
        expect([('lift_1','fixed-l1-r1','raise')])
        assert joints['lift_2'].position()<.01
        print('VERIFY CAR TRAVEL', initial_car, z(car_path), flush=True)
        assert .40 < z(car_path)[2]-initial_car[2] < .49,(initial_car,z(car_path))
        expect([('lift_1','fixed-l1-l1','lower')])
        expect([('lift_2','fixed-l2-r1','raise')])
        assert joints['lift_1'].position()<.01
        expect([('lift_2','fixed-l2-l1','lower')])
        command('lift_1','fixed-l1-stop','raise')
        until(lambda:joints['lift_1'].position()>.14,10)
        command('lift_1','fixed-l1-stop','stop')
        until(lambda:'fixed-l1-stop' in results,35)
        assert results['fixed-l1-stop']==['fail','stopped'],results
        assert .10 < joints['lift_1'].position() < .40
        print('VERIFY STOP',joints['lift_1'].position(),z(body_paths['lift_1'][1]),flush=True)
        expect([('lift_1','fixed-l1-recover','lower')])
        expect([('lift_1','fixed-l1-r2','raise'),('lift_2','fixed-l2-r2','raise')])
        expect([('lift_1','fixed-l1-l2','lower'),('lift_2','fixed-l2-l2','lower')])
        print('VERIFY PASS',flush=True)
    except Exception:
        import traceback
        traceback.print_exc()
        raise SystemExit(1)
    else:
        node.destroy_node()
        for item in arms+list(runners.values()): item.link.close()
        sim.simulation_app.close()
