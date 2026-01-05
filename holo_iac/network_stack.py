from typing import cast

from aws_cdk import Stack
from aws_cdk import aws_ec2 as ec2
from aws_cdk.aws_ec2 import ISubnet
from constructs import Construct


class HoloNetworkStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs):
        super().__init__(scope, construct_id, **kwargs)

        # ====================
        # VPC (L2, no magic)
        # ====================
        self.vpc = ec2.Vpc(
            self,
            "HoloVpc",
            ip_addresses=ec2.IpAddresses.cidr("192.167.0.0/16"),
            enable_dns_hostnames=True,
            enable_dns_support=True,
            subnet_configuration=[],  # 我自己定义 subnet
        )

        # ====================
        # Subnets (L2)
        # ====================
        self.public_subnet = ec2.Subnet(
            self,
            "HoloPublicSubnet1A",
            vpc_id=self.vpc.vpc_id,
            availability_zone="ap-northeast-1a",
            cidr_block="192.167.0.0/20",
            map_public_ip_on_launch=True,
        )

        self.private_subnet_1 = ec2.Subnet(
            self,
            "HoloPrivateSubnet1C",
            vpc_id=self.vpc.vpc_id,
            availability_zone="ap-northeast-1c",
            cidr_block="192.167.16.0/20",
        )

        self.private_subnet_2 = ec2.Subnet(
            self,
            "HoloPrivateSubnet1D",
            vpc_id=self.vpc.vpc_id,
            availability_zone="ap-northeast-1d",
            cidr_block="192.167.32.0/20",
        )

        # ====================
        # Internet Gateway (L1)
        # ====================
        igw = ec2.CfnInternetGateway(
            self,
            "HoloIgw",
            tags=[{"key": "Name", "value": "holo-igw"}],
        )

        ec2.CfnVPCGatewayAttachment(
            self,
            "HoloIgwAttachment",
            vpc_id=self.vpc.vpc_id,
            internet_gateway_id=igw.ref,
        )

        # ====================
        # Public Route Table
        # ====================

        ec2.CfnRoute(
            self,
            "PublicDefaultRoute",
            route_table_id=self.public_subnet.route_table.route_table_id,
            destination_cidr_block="0.0.0.0/0",
            gateway_id=igw.ref,
        )

        # ====================
        # Expose interfaces (for other stacks)
        # ====================
        self.public_subnet_ref = ec2.Subnet.from_subnet_attributes(
            self,
            "PublicSubnetRef",
            subnet_id=self.public_subnet.subnet_id,
            availability_zone="ap-northeast-1a",
            ipv4_cidr_block="192.167.0.0/20",
        )

        self.private_subnet_1_ref = ec2.Subnet.from_subnet_attributes(
            self,
            "PrivateSubnet1CRef",
            subnet_id=self.private_subnet_1.subnet_id,
            availability_zone="ap-northeast-1c",
            ipv4_cidr_block="192.167.16.0/20",
        )

        self.private_subnet_2_ref = ec2.Subnet.from_subnet_attributes(
            self,
            "PrivateSubnet1DRef",
            subnet_id=self.private_subnet_2.subnet_id,
            availability_zone="ap-northeast-1d",
            ipv4_cidr_block="192.167.32.0/20",
        )

        # ====================
        # Prefix List 常量
        # ====================
        PREFIX_LISTS = {
            "EC2_INSTANCE_CONNECT": "pl-08d491d20eebc3b95",
        }

        # ====================
        # Public SG
        # ====================
        self.sg_public = ec2.SecurityGroup(
            self,
            "HoloEc2SgPublic",
            vpc=self.vpc,
            security_group_name="holo-ec2-sg-public",
            description="Public SG: allow specific IP and EC2 Instance Connect",
        )

        # 固定 IP 访问（TCP 全端口，可根据需要改成 22 或 443）
        self.sg_public.add_ingress_rule(
            peer=ec2.Peer.ipv4("60.132.76.158/32"),
            connection=ec2.Port.all_tcp(),
            description="Allow TCP from fixed IP",
        )

        # AWS EC2 Instance Connect
        self.sg_public.add_ingress_rule(
            peer=ec2.Peer.prefix_list(PREFIX_LISTS["EC2_INSTANCE_CONNECT"]),
            connection=ec2.Port.all_tcp(),
            description="Allow TCP from EC2 Instance Connect",
        )

        # ====================
        # Private SG
        # ====================
        self.sg_private = ec2.SecurityGroup(
            self,
            "HoloEc2SgPrivate",
            vpc=self.vpc,
            security_group_name="holo-ec2-sg-private",
            description="Private SG: allow traffic from public SG",
        )

        # 来自 Public SG 的访问
        self.sg_private.add_ingress_rule(
            peer=self.sg_public,
            connection=ec2.Port.all_tcp(),  # 或者指定端口
            description="Allow all TCP from public SG",
        )

        # ====================
        # SSM Endpoint SG
        # ====================
        self.sg_ssm_endpoint = ec2.SecurityGroup(
            self,
            "HoloSsmEndpointSg",
            vpc=self.vpc,
            security_group_name="holo-ssm-endpoint-sg",
            description="SSM Endpoint SG: allow 443 from public and private SGs",
        )

        # # 来自 Public SG 的 HTTPS
        # self.sg_ssm_endpoint.add_ingress_rule(
        #     peer=self.sg_public,
        #     connection=ec2.Port.tcp(443),
        #     description="Allow HTTPS from public SG",
        # )

        # # 来自 Private SG 的 HTTPS
        # self.sg_ssm_endpoint.add_ingress_rule(
        #     peer=self.sg_private,
        #     connection=ec2.Port.tcp(443),
        #     description="Allow HTTPS from private SG",
        # )

        # ====================
        # 子网列表
        # ====================
        ssm_endpoint_subnets = cast(
            list[ISubnet], [self.private_subnet_1, self.private_subnet_2]
        )

        # ====================
        # SSM VPC Endpoints
        # ====================

        # 1️⃣ SSM Endpoint
        self.ssm_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "HoloSsmEndpoint",
            vpc=self.vpc,
            service=ec2.InterfaceVpcEndpointService("com.amazonaws.ap-northeast-1.ssm"),
            subnets=ec2.SubnetSelection(subnets=ssm_endpoint_subnets),
            security_groups=[self.sg_ssm_endpoint],
            private_dns_enabled=True,  # 建议开启
        )

        # 2️⃣ EC2 Messages Endpoint
        self.ec2messages_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "HoloEc2MessagesEndpoint",
            vpc=self.vpc,
            service=ec2.InterfaceVpcEndpointService(
                "com.amazonaws.ap-northeast-1.ec2messages"
            ),
            subnets=ec2.SubnetSelection(subnets=ssm_endpoint_subnets),
            security_groups=[self.sg_ssm_endpoint],
            private_dns_enabled=True,
        )

        # 3️⃣ SSM Messages Endpoint
        self.ssmmessages_endpoint = ec2.InterfaceVpcEndpoint(
            self,
            "HoloSsmMessagesEndpoint",
            vpc=self.vpc,
            service=ec2.InterfaceVpcEndpointService(
                "com.amazonaws.ap-northeast-1.ssmmessages"
            ),
            subnets=ec2.SubnetSelection(subnets=ssm_endpoint_subnets),
            security_groups=[self.sg_ssm_endpoint],
            private_dns_enabled=True,
        )

        nat_gw = ec2.CfnNatGateway(
            self,
            "RegionalNatGateway",
            vpc_id=self.vpc.vpc_id,
            connectivity_type="public",  # 公网 NAT
            availability_mode="regional",  # 启用 Regional NAT
        )

        ec2.CfnRoute(
            self,
            "Private3DefaultRoute",
            route_table_id=self.private_subnet_2.route_table.route_table_id,
            destination_cidr_block="0.0.0.0/0",
            nat_gateway_id=nat_gw.ref,
        )
