// Label + input pair. Pass as="textarea" or as="select" (with <option> children) when needed.
export default function FormField({ label, id, as = "input", children, ...props }) {
  const Tag = as;
  return (
    <div className="field">
      <label htmlFor={id}>{label}</label>
      <Tag id={id} {...props}>
        {children}
      </Tag>
    </div>
  );
}
