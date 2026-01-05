import aws_cdk as core
import aws_cdk.assertions as assertions

from holo_aws_ia_c.holo_aws_ia_c_stack import HoloAwsIaCStack

# example tests. To run these tests, uncomment this file along with the example
# resource in holo_aws_ia_c/holo_aws_ia_c_stack.py
def test_sqs_queue_created():
    app = core.App()
    stack = HoloAwsIaCStack(app, "holo-aws-ia-c")
    template = assertions.Template.from_stack(stack)

#     template.has_resource_properties("AWS::SQS::Queue", {
#         "VisibilityTimeout": 300
#     })
