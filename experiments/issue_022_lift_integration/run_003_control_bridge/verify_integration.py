import csv, os, sqlite3, time
from pathlib import Path
import rclpy
from repair_common import names
from repair_interfaces.msg import SystemStatus
from repair_interfaces.srv import EquipmentCommand
from std_msgs.msg import String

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
node.destroy_node()
rclpy.shutdown()
