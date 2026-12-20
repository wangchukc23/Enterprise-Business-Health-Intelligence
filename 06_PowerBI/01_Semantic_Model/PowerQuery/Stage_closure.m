let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_stage_closure.csv"), [Delimiter=",", Columns=12, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Stage", type text}, {"Archive", type text}, {"Folder", type text}, {"ControlsAssessed", Int64.Type}, {"ControlsPassed", Int64.Type}, {"ControlsFailed", Int64.Type}, {"ReportCount", Int64.Type}, {"SummarySHA256", type text}, {"TechnicalValidated", type logical}, {"OperationalApproval", type logical}, {"ValidatedScope", type text}, {"ContinuingLimitation", type text}}, "en-US")
in
    Typed
