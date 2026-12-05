FROM mambaorg/micromamba:2.0.5
ARG MAMBA_DOCKERFILE_ACTIVATE=1
ARG REPO_URL=https://github.com/yorki52/BIOBACT-Studio-Docker
LABEL org.opencontainers.image.source=$REPO_URL \
      org.opencontainers.image.title="BIOBACT Studio Linux tools" \
      org.opencontainers.image.version="1.7-clean-test"
ENV PYTHONUNBUFFERED=1
COPY --chown=$MAMBA_USER:$MAMBA_USER environment.yml /tmp/biobact-env.yml
RUN micromamba install -y -n base --strict-channel-priority -f /tmp/biobact-env.yml && \
    micromamba create -y -p /opt/conda/envs/amr --override-channels -c conda-forge -c bioconda --strict-channel-priority ncbi-amrfinderplus=4.2.7 && \
    micromamba clean --all --yes
COPY --chown=$MAMBA_USER:$MAMBA_USER --chmod=755 amrfinder-wrapper /opt/conda/bin/amrfinder
COPY --chown=$MAMBA_USER:$MAMBA_USER smoke_test.py build_info.py /opt/biobact/
# Separate stages give precise failures and preserve successful layers.
RUN abricate --setupdb
RUN amrfinder --update
RUN python /opt/biobact/smoke_test.py --check
RUN python /opt/biobact/build_info.py /opt/biobact/build-info
WORKDIR /tmp
CMD ["python", "/opt/biobact/smoke_test.py", "--check"]
