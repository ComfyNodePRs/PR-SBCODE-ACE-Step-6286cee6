class ExtractNode:

    @classmethod
    def INPUT_TYPES(cls):
        return {
            "required": {
                "latent": ("LATENT",),
            }
        }

    RETURN_TYPES = ("LATENT",)
    RETURN_NAMES = ("latent",)
    FUNCTION = "extract"
    CATEGORY = "SBCODE"

    def extract(self, latent):
        print("[ExtractNode] Extract")

        return (latent,)


NODE_CLASS_MAPPINGS = {"ExtractNode": ExtractNode}

NODE_DISPLAY_NAME_MAPPINGS = {"ExtractNode": "ACE-Step 1.5 Extract"}
