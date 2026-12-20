let
    Source = Csv.Document(File.Contents(pSourceFolder & "\bi_distributions.csv"), [Delimiter=",", Columns=18, Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    EmptyToNull = Table.ReplaceValue(Headers, "", null, Replacer.ReplaceValue, Table.ColumnNames(Headers)),
    Typed = Table.TransformColumnTypes(EmptyToNull, {{"Department", type text}, {"Measure", type text}, {"N", Int64.Type}, {"Min", type number}, {"Max", type number}, {"Mean", type number}, {"Median", type number}, {"Q1", type number}, {"Q3", type number}, {"P95", type number}, {"Std_Population", type number}, {"Skewness", type number}, {"IQR", type number}, {"Lower_Fence", type number}, {"Upper_Fence", type number}, {"IQR_Flags", Int64.Type}, {"Zero", Int64.Type}, {"Negative", Int64.Type}}, "en-US")
in
    Typed
