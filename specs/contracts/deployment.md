# Deployment boundary

## 1. Current inputs

[Render configuration](../../render.yaml) specifies a Python web service, installs the
[direct pins](../../requirements.txt) and starts Gunicorn. It declares session, database
and AI settings. It omits the storage credentials and a Python version selection.
Use the [configuration contract](configuration.md) for runtime inputs. The build and start commands are in the service definition. No live deployment is assumed.

The [AI client](../../app/ai.py) can wait 300 seconds on a chat request. The tool loop can
call it more than once. The service definition gives no worker timeout override.
[Gunicorn 23](https://raw.githubusercontent.com/benoitc/gunicorn/23.0.0/gunicorn/config.py)
defaults to terminating a worker after 30 seconds of silence. This is a risk for long
synchronous calls. The actual host and proxy limits remain unverified.

## 2. Requirements for a future release

- Pin the interpreter. Verify the locked installation and entry point in a clean build.
  Include templates, scripts, styles, runtime tooltips and required configuration.
  Exclude credentials, historical databases, test data and private uploads.
  Git ignore rules alone do not define the deployment package.
- Apply versioned schema changes once before web startup. Verify compatibility before serving.
  The current [startup path](../architecture/overview.md#1-runtime) still changes schema.
- Budget total operation time inside the worker and proxy limits.
  Exercise slow model responses, cancellation and repeated submissions.
- Check authenticated pages, student access, private images and the primary workflow in isolation.
  Test a return to the previous compatible release. Use the
  [pilot decision](../roadmap.md#section-6-deployment-decision) to compare hosting options.
