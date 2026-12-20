import { Toaster as Sonner, toast } from "sonner"
import { useLook } from "../../services/look"
import "./sonner.css"

// Notes at the bottom follow the Night / Day look: light words on dark glass at night, dark words on bright glass by day.
const Toaster = (props) => {
  const [look] = useLook();
  return (
    <Sonner
      theme={look === "day" ? "light" : "dark"}
      className="toaster group sp-toaster"
      toastOptions={{
        classNames: {
          toast: "sp-toast",
          description: "sp-toast__desc",
          actionButton: "sp-toast__action",
          cancelButton: "sp-toast__cancel",
        },
      }}
      {...props} />
  );
}

export { Toaster, toast }
