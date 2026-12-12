import csv, os, sqlite3, time
from pathlib import Path
import rclpy
from repair_common import names
from repair_interfaces.msg import SystemStatus
from repair_interfaces.srv import EquipmentCommand
from std_msgs.msg import String
from collections import Counter
from sensor_msgs.msg import LaserScan
from nav_msgs.msg import Odometry
from rosgraph_msgs.msg import Clock
from tf2_msgs.msg import TFMessage
from geometry_msgs.msg import Twist
from rclpy.qos import qos_profile_sensor_data, QoSProfile, DurabilityPolicy

rclpy.init()
node=rclpy.create_node('issue22_control_validation')
root=Path(os.environ['ISSUE22_RUN_DIR'])
status={}
transitions=[]
results=[]
def on_status(msg):
    for e in msg.equipment:
        item=(e.state,e.position,e.command)
        if status.get(e.equipment_id)!=item:
            status[e.equipment_id]=item
            transitions.append((time.time(),e.equipment_id,*item))
            print('P4 STATUS',transitions[-1])
subscriptions=[node.create_subscription(SystemStatus,names.SYSTEM_STATUS,on_status,10)]
for k in ('lift_1','lift_2'):
    subscriptions.append(node.create_subscription(String,f'/{k}/equip_result',lambda m,k=k: (results.append((k,m.data)),print('P4 ISAAC',k,m.data)),10))
counts=Counter()
latest={}
arm_results={}
scans={}
clock_stamps=set()
clock_gids=set()
clock_state=[0.0,0]
robots=('robot1','robot2')
arm_pubs={}
drive_pubs={}
def clock_callback(msg,info):
    counts['clock']+=1
    stamp=msg.clock.sec+1e-9*msg.clock.nanosec
    clock_state[0]=max(stamp,clock_state[0])
    if stamp in clock_stamps: clock_state[1]+=1
    clock_stamps.add(stamp)
    if info.get('publisher_gid') is not None:
        clock_gids.add(bytes(info['publisher_gid']).hex())
def scan_callback(k,msg):
    counts[k+'/scan']+=1
    scans[k]=(msg.header.frame_id,len(msg.ranges),sum(r<msg.range_max for r in msg.ranges))
def odom_callback(k,msg):
    counts[k+'/odom']+=1
    p=msg.pose.pose.position
    latest[k]=(p.x,p.y)
def arm_callback(k,msg):
    arm_results[k]=msg.data
    print('DUAL ARM',k,msg.data,flush=True)
subscriptions.append(node.create_subscription(Clock,'/clock',clock_callback,qos_profile_sensor_data))
for k in robots:
    for kind,typ,cb,qos in [
        ('scan',LaserScan,lambda m,k=k:scan_callback(k,m),qos_profile_sensor_data),
        ('odom',Odometry,lambda m,k=k:odom_callback(k,m),qos_profile_sensor_data),
        ('tf',TFMessage,lambda m,k=k:counts.update([k+'/tf']),qos_profile_sensor_data),
        ('tf_static',TFMessage,lambda m,k=k:counts.update([k+'/tf_static']),QoSProfile(depth=10,durability=DurabilityPolicy.TRANSIENT_LOCAL)),
        ('arm_result',String,lambda m,k=k:arm_callback(k,m),10),
    ]:
        def bind(fn):
            return lambda m: fn(m)
        subscriptions.append(node.create_subscription(typ,f'/{k}/{kind}',bind(cb),qos))
    arm_pubs[k]=node.create_publisher(String,f'/{k}/arm_cmd',10)
    drive_pubs[k]=node.create_publisher(Twist,f'/{k}/cmd_vel',10)
client=node.create_client(EquipmentCommand,names.EQUIPMENT_COMMAND)
assert client.wait_for_service(timeout_sec=60)
def spin_until(ok, timeout=40):
    end=time.monotonic()+timeout
    while not ok() and time.monotonic()<end:
        rclpy.spin_once(node,timeout_sec=.1)
    assert ok(),(status,results)
def call(k,op):
    request=EquipmentCommand.Request()
    request.equipment_id=k
    request.operation=op
    print('P4 SEND',time.time(),k,op)
    future=client.call_async(request)
    spin_until(future.done,10)
    print('P4 SERVICE',future.result())
    assert future.result().accepted,future.result()
def lift(k,op):
    expected={'raise':'raised','lower':'lowered'}[op]
    i=len(results)
    call(k,op)
    spin_until(lambda: any(item==k and data.endswith(' ok') for item,data in results[i:]) and status.get(k,(0,''))[1]==expected)
spin_until(lambda:len(status)>=2 and node.count_subscribers('/lift_1/equip_cmd') and node.count_subscribers('/lift_2/equip_cmd'),60)
spin_until(lambda:len(scans)==2 and len(latest)==2,40)
began=time.monotonic()
sample_file=(root/'measurements.csv').open('w',newline='')
sample=csv.writer(sample_file)
sample.writerow(['wall_s','sim_s','series','scan_count','odom_count','tf_count','tf_static_count','clock_count','x_m','y_m'])
def record():
    for k in robots:
        sample.writerow([time.monotonic()-began,clock_state[0],k,counts[k+'/scan'],counts[k+'/odom'],
                         counts[k+'/tf'],counts[k+'/tf_static'],counts['clock'],*latest.get(k,(None,None))])
    sample_file.flush()
record()
for k in ('lift_1','lift_2'):
    for op in ('raise','lower'): lift(k,op)
i=len(results)
call('lift_1','raise')
spin_until(lambda:any(k=='lift_1' and ' phase ' in data for k,data in results[i:]),10)
time.sleep(.75)
call('lift_1','stop')
spin_until(lambda:status.get('lift_1',(0,''))[1]=='unknown')
lift('lift_1','lower')
with (root/'status.csv').open('w',newline='') as file:
    writer=csv.writer(file)
    writer.writerow(['unix_s','equipment_id','state','position','command'])
    writer.writerows(transitions)
con=sqlite3.connect(f'file:{root / "lift_test.db"}?mode=ro',uri=True)
fields=[row[1] for row in con.execute('pragma table_info(equipment_log)')]
rows=con.execute('select * from equipment_log').fetchall()
with (root/'db_equipment.csv').open('w',newline='') as file:
    writer=csv.writer(file)
    writer.writerow(fields)
    writer.writerows(rows)
for row in rows: print('P4 DB',dict(zip(fields,row)))
assert sum('SUCCESS' in row for row in rows)>=5,rows
print('P4 PASS')
import math
for k in robots:
    before=latest.copy()
    drive_end=time.monotonic()+3
    while time.monotonic()<drive_end:
        cmd=Twist()
        cmd.linear.x=.20
        drive_pubs[k].publish(cmd)
        rclpy.spin_once(node,timeout_sec=.1)
    drive_pubs[k].publish(Twist())
    print('DUAL DRIVE',k,before,latest,flush=True)
    record()

for k,item in zip(robots,('driver','wrench')):
    arm_pubs[k].publish(String(data=f'dual-{k}-pick pick {item}'))

last_print=0
while time.monotonic()-began<302:
    rclpy.spin_once(node,timeout_sec=.15)
    elapsed=time.monotonic()-began
    if elapsed-last_print>=5:
        record()
        last_print=elapsed
        print('DUAL TRACK',round(elapsed,2),clock_state[0],dict(counts),scans,clock_gids,flush=True)
record()
sample_file.close()
print('DUAL TOTALS',round(time.monotonic()-began,2),clock_state,dict(counts),scans,clock_gids,arm_results,flush=True)
assert all(counts[k+'/scan']>500 and counts[k+'/odom']>500 and counts[k+'/tf_static'] for k in robots),counts
assert len(clock_gids)<=1,clock_gids
assert clock_state[1]==0,clock_state
assert .96 < counts['clock']/counts['robot1/odom'] < 1.04, counts
print('DUAL STABILITY PASS',flush=True)
node.destroy_node()
rclpy.shutdown()
