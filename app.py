import aws_cdk as cdk

from holo_iac.compute_stack import HoloComputeStack
from holo_iac.iam_stack import HoloIamStack
from holo_iac.network_stack import HoloNetworkStack

app = cdk.App()
network_stack = HoloNetworkStack(
    app,
    "HoloNetworkStack",
)

iam_stack = HoloIamStack(app, "HoloIamStack")

# 这里用 iam_stack.ec2_role.role_arn 作为参数
compute_stack = HoloComputeStack(
    app,
    "HoloComputeStack",
    network_stack=network_stack,
    iam_role_arn=iam_stack.ec2_role.role_arn,
)

# 显式声明依赖
compute_stack.add_dependency(network_stack)
compute_stack.add_dependency(iam_stack)

app.synth()
