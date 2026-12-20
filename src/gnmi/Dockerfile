FROM python:3.12-slim

WORKDIR /app

RUN pip install --no-cache-dir grpcio==1.68.1 grpcio-tools==1.68.1 protobuf==5.29.1 pyang==2.6.1 "setuptools<81"

COPY gnmi.proto kpi_store.py gnmi_server.py gnmi_client.py ./


RUN python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. gnmi.proto

VOLUME ["/data"]
EXPOSE 50051 9999/udp

CMD ["python", "gnmi_server.py"]
