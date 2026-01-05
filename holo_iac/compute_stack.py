# compute_stack.py
from typing import cast

from aws_cdk import Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk import aws_iam as iam
from aws_cdk.aws_ec2 import ISubnet
from constructs import Construct

from holo_iac.network_stack import HoloNetworkStack


class HoloComputeStack(Stack):
    def __init__(
        self,
        scope: Construct,
        construct_id: str,
        network_stack: HoloNetworkStack,
        iam_role_arn: str,
        **kwargs,
    ):
        super().__init__(scope, construct_id, **kwargs)

        # 引入 VPC 和子网
        vpc = network_stack.vpc
        public_subnet = network_stack.public_subnet  # public 1
        private_subnet = network_stack.private_subnet_2  # private 3

        # 引入 IAM Role
        ec2_role = iam.Role.from_role_arn(
            self, "ImportedEc2Role", role_arn=iam_role_arn
        )

        # 公有 EC2
        self.public_ec2 = ec2.Instance(
            self,
            "PublicEc2",
            instance_type=ec2.InstanceType("t3.micro"),  # 最小规格
            machine_image=ec2.MachineImage.latest_amazon_linux(
                generation=ec2.AmazonLinuxGeneration.AMAZON_LINUX_2023
            ),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnets=cast(list[ISubnet], [public_subnet])
            ),
            role=ec2_role,
            security_group=network_stack.sg_public,
        )

        # 私有 EC2
        self.private_ec2 = ec2.Instance(
            self,
            "PrivateEc2",
            instance_type=ec2.InstanceType("t3.micro"),
            machine_image=ec2.MachineImage.latest_amazon_linux(
                generation=ec2.AmazonLinuxGeneration.AMAZON_LINUX_2023
            ),
            vpc=vpc,
            vpc_subnets=ec2.SubnetSelection(
                subnets=cast(list[ISubnet], [private_subnet])
            ),
            role=ec2_role,
            security_group=network_stack.sg_private,
        )
